"""Cœur financier M4 : imputation, idempotence, reçus et annulation."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.errors import ApiError
from app.core.finance import (
    AllocationStatus,
    CancellationStatus,
    PaymentMethod,
    PaymentStatus,
)
from app.core.structure import StudentFeeStatus
from app.models.academic import AcademicYear
from app.models.fees import StudentFee
from app.models.mixins import utcnow
from app.models.payments import (
    CancellationRequest,
    IdempotencyKey,
    Payment,
    PaymentAllocation,
    Receipt,
    ReceiptCounter,
)
from app.models.student import Enrollment
from app.schemas.payments import AllocationOut, PaymentCreate, PaymentOut


def _normalize_paid_at(value: datetime | None) -> datetime:
    """Toute date est stockée en UTC, même si le client l'envoie naïve."""
    paid_at = value or utcnow()
    return paid_at.replace(tzinfo=UTC) if paid_at.tzinfo is None else paid_at.astimezone(UTC)


def _scoped_enrollment(db: Session, enrollment_id: uuid.UUID, school_id: uuid.UUID) -> Enrollment:
    enrollment = db.get(Enrollment, enrollment_id)
    if enrollment is None or enrollment.school_id != school_id:
        raise ApiError(404, "ENROLLMENT_NOT_FOUND", "Inscription introuvable")
    return enrollment


def _reserve_idempotency(
    db: Session, school_id: uuid.UUID, key: str
) -> tuple[IdempotencyKey | None, dict[str, Any] | None]:
    """Réserver une clé ; renvoyer la réponse mémorisée en cas de répétition."""
    for _ in range(4):
        now = utcnow()
        inserted = db.scalar(
            pg_insert(IdempotencyKey)
            .values(
                id=uuid.uuid4(),
                school_id=school_id,
                key=key,
                response=None,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=["school_id", "key"])
            .returning(IdempotencyKey.id)
        )
        if inserted is not None:
            row = db.get(IdempotencyKey, inserted)
            assert row is not None
            return row, None

        row = db.scalar(
            select(IdempotencyKey)
            .where(IdempotencyKey.school_id == school_id, IdempotencyKey.key == key)
            .with_for_update()
        )
        if row is not None and row.response is not None:
            return None, row.response
    raise ApiError(409, "IDEMPOTENCY_CONFLICT", "Clé d'idempotence momentanément indisponible")


def _next_receipt_number(db: Session, school_id: uuid.UUID, year: AcademicYear) -> str:
    """Numéro séquentiel verrouillé, sans trou, par école et par année scolaire."""
    now = utcnow()
    db.execute(
        pg_insert(ReceiptCounter)
        .values(
            id=uuid.uuid4(),
            school_id=school_id,
            academic_year_id=year.id,
            last_number=0,
            created_at=now,
            updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["school_id", "academic_year_id"])
    )
    counter = db.scalar(
        select(ReceiptCounter)
        .where(
            ReceiptCounter.school_id == school_id,
            ReceiptCounter.academic_year_id == year.id,
        )
        .with_for_update()
    )
    assert counter is not None
    counter.last_number += 1
    db.flush()
    return f"R-{year.start_date.year}-{counter.last_number:06d}"


def recalculate_fees(db: Session, fee_ids: list[uuid.UUID]) -> None:
    """Recalculer `amount_paid` et le statut depuis les imputations valides."""
    if not fee_ids:
        return
    fees = list(
        db.scalars(select(StudentFee).where(StudentFee.id.in_(fee_ids)).with_for_update()).all()
    )
    for fee in fees:
        total = db.scalar(
            select(func.coalesce(func.sum(PaymentAllocation.amount), 0))
            .join(Payment, Payment.id == PaymentAllocation.payment_id)
            .where(
                PaymentAllocation.student_fee_id == fee.id,
                PaymentAllocation.status == AllocationStatus.VALID,
                Payment.status == PaymentStatus.VALID,
            )
        )
        fee.amount_paid = int(total or 0)
        if fee.status is not StudentFeeStatus.CANCELLED:
            if fee.amount_paid >= fee.amount_due:
                fee.status = StudentFeeStatus.PAID
            elif fee.amount_paid > 0:
                fee.status = StudentFeeStatus.PARTIAL
            else:
                fee.status = StudentFeeStatus.UNPAID


def _build_payment_out(
    payment: Payment, allocations: list[PaymentAllocation], number: str
) -> PaymentOut:
    return PaymentOut(
        id=payment.id,
        school_id=payment.school_id,
        student_id=payment.student_id,
        enrollment_id=payment.enrollment_id,
        amount=payment.amount,
        method=payment.method,
        reference=payment.reference,
        paid_at=payment.paid_at,
        payer_name=payment.payer_name,
        received_by=payment.received_by,
        status=payment.status,
        unallocated_amount=payment.unallocated_amount,
        idempotency_key=payment.idempotency_key,
        allocations=[AllocationOut.model_validate(item) for item in allocations],
        receipt_number=number,
    )


def _resolve_allocations(
    db: Session,
    payload: PaymentCreate,
    enrollment: Enrollment,
    school_id: uuid.UUID,
) -> tuple[list[tuple[uuid.UUID, int]], int]:
    """Choisir les échéances à imputer, par ancienneté ou explicitement."""
    fees = list(
        db.scalars(
            select(StudentFee)
            .where(
                StudentFee.school_id == school_id,
                StudentFee.enrollment_id == enrollment.id,
                StudentFee.status != StudentFeeStatus.CANCELLED,
            )
            .order_by(StudentFee.due_date, StudentFee.id)
            .with_for_update()
        ).all()
    )
    balances = {fee.id: fee.amount_due - fee.amount_paid for fee in fees}
    if payload.allocations is not None:
        resultat: list[tuple[uuid.UUID, int]] = []
        for item in payload.allocations:
            if item.student_fee_id not in balances:
                raise ApiError(404, "STUDENT_FEE_NOT_FOUND", "Échéance introuvable")
            if item.amount > balances[item.student_fee_id]:
                raise ApiError(
                    400,
                    "PAYMENT_EXCEEDS_BALANCE",
                    "Une imputation dépasse le solde de l'échéance",
                )
            resultat.append((item.student_fee_id, item.amount))
        return resultat, 0

    reste = payload.amount
    resultat = []
    for fee in fees:
        if reste == 0:
            break
        part = min(reste, balances[fee.id])
        if part > 0:
            resultat.append((fee.id, part))
            reste -= part
    if reste and not payload.allow_advance:
        raise ApiError(
            400,
            "PAYMENT_EXCEEDS_BALANCE",
            "Le montant dépasse le solde dû (allow_advance requis)",
        )
    return resultat, reste


def create_payment(
    db: Session,
    *,
    school_id: uuid.UUID,
    user_id: uuid.UUID,
    key: str,
    payload: PaymentCreate,
    ip: str | None = None,
) -> tuple[PaymentOut, bool]:
    """Créer un paiement dans la transaction courante ; `False` = réponse rejouée."""
    row, replay = _reserve_idempotency(db, school_id, key)
    if row is None:
        assert replay is not None
        return PaymentOut.model_validate(replay), False

    enrollment = _scoped_enrollment(db, payload.enrollment_id, school_id)
    year = db.get(AcademicYear, enrollment.academic_year_id)
    if year is None or year.school_id != school_id:
        raise ApiError(404, "YEAR_NOT_FOUND", "Année scolaire introuvable")
    if year.closed_at is not None:
        raise ApiError(409, "YEAR_CLOSED", "Cette année scolaire est clôturée")

    allocations, avance = _resolve_allocations(db, payload, enrollment, school_id)
    paid_at = _normalize_paid_at(payload.paid_at)
    payment = Payment(
        school_id=school_id,
        student_id=enrollment.student_id,
        enrollment_id=enrollment.id,
        amount=payload.amount,
        method=payload.method,
        reference=payload.reference,
        paid_at=paid_at,
        payer_name=payload.payer_name,
        received_by=user_id,
        status=PaymentStatus.VALID,
        unallocated_amount=avance,
        idempotency_key=key,
    )
    db.add(payment)
    db.flush()

    lignes: list[PaymentAllocation] = []
    for fee_id, amount in allocations:
        ligne = PaymentAllocation(
            school_id=school_id,
            payment_id=payment.id,
            student_fee_id=fee_id,
            amount=amount,
            status=AllocationStatus.VALID,
        )
        db.add(ligne)
        lignes.append(ligne)
    db.flush()
    recalculate_fees(db, [fee_id for fee_id, _ in allocations])

    number = _next_receipt_number(db, school_id, year)
    receipt = Receipt(
        school_id=school_id,
        payment_id=payment.id,
        academic_year_id=year.id,
        number=number,
        issued_at=paid_at,
    )
    db.add(receipt)
    db.flush()

    resultat = _build_payment_out(payment, lignes, number)
    row.response = resultat.model_dump(mode="json")
    log_audit(
        db,
        action="PAYMENT_CREATED",
        entity="payment",
        entity_id=str(payment.id),
        user_id=user_id,
        school_id=school_id,
        ip=ip,
        after={"amount": payment.amount, "method": payment.method.value, "receipt": number},
    )
    db.flush()
    return resultat, True


def approve_cancellation(
    db: Session,
    request: CancellationRequest,
    *,
    reviewer_id: uuid.UUID,
    reason: str | None,
    ip: str | None = None,
) -> None:
    """Annuler le paiement, ses imputations et son reçu, puis recalculer les soldes."""
    payment = db.get(Payment, request.payment_id)
    if payment is None or payment.status is not PaymentStatus.VALID:
        raise ApiError(409, "PAYMENT_ALREADY_CANCELLED", "Ce paiement est déjà annulé")
    request.status = CancellationStatus.APPROVED
    request.reviewed_by = reviewer_id
    request.reviewed_at = utcnow()
    request.decision_reason = reason
    payment.status = PaymentStatus.CANCELLED

    allocations = list(
        db.scalars(
            select(PaymentAllocation)
            .where(PaymentAllocation.payment_id == payment.id)
            .with_for_update()
        ).all()
    )
    for item in allocations:
        item.status = AllocationStatus.CANCELLED
    receipt = db.scalar(select(Receipt).where(Receipt.payment_id == payment.id))
    if receipt is not None:
        receipt.cancelled_at = utcnow()
    db.flush()
    recalculate_fees(db, [item.student_fee_id for item in allocations])
    log_audit(
        db,
        action="PAYMENT_CANCELLED",
        entity="payment",
        entity_id=str(payment.id),
        user_id=reviewer_id,
        school_id=request.school_id,
        ip=ip,
        before={"status": PaymentStatus.VALID.value},
        after={"status": PaymentStatus.CANCELLED.value, "reason": request.reason},
    )


def reject_cancellation(
    db: Session,
    request: CancellationRequest,
    *,
    reviewer_id: uuid.UUID,
    reason: str | None,
    ip: str | None = None,
) -> None:
    """Refuser une demande sans toucher au paiement."""
    request.status = CancellationStatus.REJECTED
    request.reviewed_by = reviewer_id
    request.reviewed_at = utcnow()
    request.decision_reason = reason
    log_audit(
        db,
        action="CANCELLATION_REJECTED",
        entity="cancellation_request",
        entity_id=str(request.id),
        user_id=reviewer_id,
        school_id=request.school_id,
        ip=ip,
        after={"reason": reason},
    )


def expected_amounts_for_date(db: Session, school_id: uuid.UUID, day: date) -> dict[str, int]:
    """Totaux attendus par moyen de paiement, hors paiements annulés."""
    resultat = {method.value: 0 for method in PaymentMethod}
    lignes = db.execute(
        select(Payment.method, func.coalesce(func.sum(Payment.amount), 0))
        .where(
            Payment.school_id == school_id,
            Payment.status == PaymentStatus.VALID,
            func.date(Payment.paid_at) == day,
        )
        .group_by(Payment.method)
    ).all()
    for method, total in lignes:
        resultat[method.value] = int(total)
    return resultat
