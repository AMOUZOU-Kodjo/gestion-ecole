"""Paiements, reçus, annulations et clôtures de caisse (M4)."""

from datetime import UTC, datetime
from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.finance import CancellationStatus, CashClosingStatus, PaymentStatus
from app.core.pagination import Paginated, paginate
from app.core.receipts import sign_receipt, verify_signature, verify_url
from app.core.roles import Role
from app.core.scoping import get_scoped
from app.core.structure import StudentFeeStatus
from app.models.academic import Classroom
from app.models.fees import StudentFee
from app.models.payments import (
    CancellationRequest,
    CashClosing,
    Payment,
    PaymentAllocation,
    Receipt,
)
from app.models.school import School
from app.models.student import Enrollment, Student
from app.models.user import User
from app.schemas.payments import (
    CancellationCreate,
    CancellationOut,
    CashClosingCreate,
    CashClosingOut,
    DecisionCreate,
    PaymentCreate,
    PaymentOut,
    ReceiptOut,
    ReceiptVerificationOut,
)
from app.services.payments import (
    approve_cancellation,
    create_payment,
    expected_amounts_for_date,
    reject_cancellation,
)
from app.services.receipt_pdf import render_receipt_pdf

router = APIRouter(tags=["payments"])
DbSession = Annotated[Session, Depends(get_db)]
Casher = Annotated[User, Depends(require_roles(Role.ACCOUNTANT, Role.DIRECTOR))]
Director = Annotated[User, Depends(require_roles(Role.DIRECTOR))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    return get_scoped(db, model, entity_id, school_id, code)


def _receipt_out(db: Session, receipt: Receipt, school_id: UUID) -> ReceiptOut:
    return ReceiptOut(
        id=receipt.id,
        school_id=receipt.school_id,
        payment_id=receipt.payment_id,
        number=receipt.number,
        issued_at=receipt.issued_at,
        cancelled_at=receipt.cancelled_at,
        signature=sign_receipt(school_id, receipt.number),
        verify_url=verify_url(school_id, receipt.number),
    )


@router.post(
    "/payments",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer un paiement (clé Idempotency-Key obligatoire)",
)
def create_payment_route(
    payload: PaymentCreate,
    response: Response,
    request: Request,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    _writable: WritableSchool,
) -> PaymentOut:
    """Encaisser dans une transaction : imputation, reçu et journalisation."""
    if len(idempotency_key) > 120:
        raise ApiError(422, "VALIDATION_ERROR", "Idempotency-Key trop longue")
    try:
        resultat, cree = create_payment(
            db,
            school_id=school_id,
            user_id=cashier.id,
            key=idempotency_key,
            payload=payload,
            ip=_client_ip(request),
        )
        db.commit()
    except ApiError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "PAYMENT_CONFLICT", "Conflit lors de l'enregistrement") from exc
    if not cree:
        response.status_code = status.HTTP_200_OK
    return resultat


@router.get(
    "/payments",
    response_model=Paginated[PaymentOut],
    summary="Lister les paiements de l'école",
)
def list_payments(
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[PaymentOut]:
    """Journal des encaissements, du plus récent au plus ancien."""
    resultat = paginate(
        db,
        select(Payment)
        .where(Payment.school_id == school_id)
        .order_by(Payment.paid_at.desc(), Payment.id),
        page,
        page_size,
    )
    items = []
    for payment in resultat.items:
        allocations = list(
            db.scalars(
                select(PaymentAllocation).where(PaymentAllocation.payment_id == payment.id)
            ).all()
        )
        receipt = db.scalar(select(Receipt).where(Receipt.payment_id == payment.id))
        assert receipt is not None
        items.append(
            PaymentOut(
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
                allocations=[cast(Any, item) for item in allocations],
                receipt_number=receipt.number,
            )
        )
    return Paginated(
        items=items, total=resultat.total, page=resultat.page, page_size=resultat.page_size
    )


@router.get("/payments/{payment_id}", response_model=PaymentOut, summary="Lire un paiement")
def get_payment(
    payment_id: UUID,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
) -> PaymentOut:
    """Détail d'un encaissement de l'école du jeton."""
    payment = _scoped(db, Payment, payment_id, school_id, "PAYMENT_NOT_FOUND")
    allocations = list(
        db.scalars(
            select(PaymentAllocation).where(PaymentAllocation.payment_id == payment.id)
        ).all()
    )
    receipt = db.scalar(select(Receipt).where(Receipt.payment_id == payment.id))
    assert receipt is not None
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
        allocations=cast(Any, allocations),
        receipt_number=receipt.number,
    )


@router.post(
    "/payments/{payment_id}/cancellation-requests",
    response_model=CancellationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Demander l'annulation d'un paiement",
)
def request_cancellation(
    payment_id: UUID,
    payload: CancellationCreate,
    request: Request,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> CancellationRequest:
    """Le caissier demande ; le directeur décidera séparément (RG9)."""
    payment = _scoped(db, Payment, payment_id, school_id, "PAYMENT_NOT_FOUND")
    if payment.status is not PaymentStatus.VALID:
        raise ApiError(409, "PAYMENT_ALREADY_CANCELLED", "Ce paiement est déjà annulé")
    if (
        db.scalar(
            select(CancellationRequest).where(
                CancellationRequest.payment_id == payment.id,
                CancellationRequest.status == CancellationStatus.PENDING,
            )
        )
        is not None
    ):
        raise ApiError(409, "CANCELLATION_PENDING", "Une demande est déjà en attente")
    demande = CancellationRequest(
        school_id=school_id,
        payment_id=payment.id,
        requested_by=cashier.id,
        reason=payload.reason,
        status=CancellationStatus.PENDING,
    )
    db.add(demande)
    db.flush()
    log_audit(
        db,
        action="CANCELLATION_REQUESTED",
        entity="payment",
        entity_id=str(payment.id),
        user_id=cashier.id,
        school_id=school_id,
        ip=_client_ip(request),
        after={"reason": payload.reason},
    )
    db.commit()
    db.refresh(demande)
    return demande


@router.get(
    "/cancellation-requests",
    response_model=Paginated[CancellationOut],
    summary="Lister les demandes d'annulation",
)
def list_cancellation_requests(
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[CancellationOut]:
    """Demandes d'annulation de l'école."""
    resultat = paginate(
        db,
        select(CancellationRequest)
        .where(CancellationRequest.school_id == school_id)
        .order_by(CancellationRequest.created_at.desc(), CancellationRequest.id),
        page,
        page_size,
    )
    return cast(Paginated[CancellationOut], resultat)


def _decide_cancellation(
    demande_id: UUID,
    payload: DecisionCreate,
    request: Request,
    db: Session,
    director: User,
    school_id: UUID,
    approve: bool,
) -> CancellationRequest:
    demande = _scoped(db, CancellationRequest, demande_id, school_id, "CANCELLATION_NOT_FOUND")
    if demande.status is not CancellationStatus.PENDING:
        raise ApiError(409, "CANCELLATION_ALREADY_DECIDED", "Cette demande est déjà traitée")
    try:
        if approve:
            approve_cancellation(
                db,
                demande,
                reviewer_id=director.id,
                reason=payload.reason,
                ip=_client_ip(request),
            )
        else:
            reject_cancellation(
                db,
                demande,
                reviewer_id=director.id,
                reason=payload.reason,
                ip=_client_ip(request),
            )
        db.commit()
    except ApiError:
        db.rollback()
        raise
    db.refresh(demande)
    return demande


@router.post(
    "/cancellation-requests/{demande_id}/approve",
    response_model=CancellationOut,
    summary="Approuver une annulation (directeur)",
)
def approve_cancellation_route(
    demande_id: UUID,
    payload: DecisionCreate,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> CancellationRequest:
    """Annuler le paiement et recalculer les soldes dans la même transaction."""
    return _decide_cancellation(demande_id, payload, request, db, director, school_id, True)


@router.post(
    "/cancellation-requests/{demande_id}/reject",
    response_model=CancellationOut,
    summary="Rejeter une annulation (directeur)",
)
def reject_cancellation_route(
    demande_id: UUID,
    payload: DecisionCreate,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> CancellationRequest:
    """Refuser la demande sans modifier le paiement."""
    return _decide_cancellation(demande_id, payload, request, db, director, school_id, False)


@router.get("/receipts", response_model=Paginated[ReceiptOut], summary="Lister les reçus")
def list_receipts(
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[ReceiptOut]:
    """Reçus de l'école, du plus récent au plus ancien."""
    resultat = paginate(
        db,
        select(Receipt)
        .where(Receipt.school_id == school_id)
        .order_by(Receipt.issued_at.desc(), Receipt.id),
        page,
        page_size,
    )
    return Paginated(
        items=[_receipt_out(db, item, school_id) for item in resultat.items],
        total=resultat.total,
        page=resultat.page,
        page_size=resultat.page_size,
    )


@router.get("/receipts/{receipt_id}", response_model=ReceiptOut, summary="Lire un reçu")
def get_receipt(
    receipt_id: UUID,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
) -> ReceiptOut:
    """Métadonnées d'un reçu, avec signature de vérification."""
    receipt = _scoped(db, Receipt, receipt_id, school_id, "RECEIPT_NOT_FOUND")
    return _receipt_out(db, receipt, school_id)


@router.get(
    "/receipts/{receipt_id}/pdf",
    response_class=Response,
    summary="Télécharger le reçu au format PDF (A5)",
)
def receipt_pdf(
    receipt_id: UUID,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
) -> Response:
    """PDF généré à la demande, jamais stocké sur le serveur."""
    receipt = _scoped(db, Receipt, receipt_id, school_id, "RECEIPT_NOT_FOUND")
    payment = db.get(Payment, receipt.payment_id)
    assert payment is not None
    enrollment = db.get(Enrollment, payment.enrollment_id)
    student = db.get(Student, payment.student_id)
    assert enrollment is not None and student is not None
    classroom = db.get(Classroom, enrollment.classroom_id)
    assert classroom is not None
    ecole = db.get(School, school_id)
    assert ecole is not None

    details = []
    lignes = list(
        db.scalars(
            select(PaymentAllocation).where(PaymentAllocation.payment_id == payment.id)
        ).all()
    )
    for ligne in lignes:
        fee = db.get(StudentFee, ligne.student_fee_id)
        assert fee is not None
        details.append((fee.label, ligne.amount))
    solde = sum(
        fee.amount_due - fee.amount_paid
        for fee in db.scalars(
            select(StudentFee).where(
                StudentFee.enrollment_id == enrollment.id,
                StudentFee.status != StudentFeeStatus.CANCELLED,
            )
        ).all()
    )

    contenu = render_receipt_pdf(
        school_name=ecole.name,
        school_address=ecole.address or "",
        school_phone=ecole.phone or "",
        receipt_header=ecole.receipt_header or ecole.name,
        number=receipt.number,
        issued_at=receipt.issued_at,
        student_name=f"{student.first_name} {student.last_name}",
        classroom_name=classroom.name,
        payer_name=payment.payer_name,
        method=payment.method,
        reference=payment.reference,
        amount=payment.amount,
        balance=solde,
        details=details,
        verify_url=verify_url(school_id, receipt.number),
        cancelled_at=receipt.cancelled_at,
    )
    return Response(
        content=contenu,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{receipt.number}.pdf"'},
    )


@router.get(
    "/public/receipts/verify",
    response_model=ReceiptVerificationOut,
    summary="Vérifier publiquement un reçu",
)
def verify_receipt(
    school_id: UUID,
    number: str,
    signature: str,
    db: DbSession,
) -> ReceiptVerificationOut:
    """Vérification HMAC sans connexion ; aucune donnée sensible n'est exposée."""
    receipt = db.scalar(
        select(Receipt).where(Receipt.school_id == school_id, Receipt.number == number)
    )
    if receipt is None or not verify_signature(school_id, number, signature):
        raise ApiError(404, "RECEIPT_NOT_FOUND", "Reçu introuvable")
    payment = db.get(Payment, receipt.payment_id)
    student = db.get(Student, payment.student_id) if payment else None
    ecole = db.get(School, school_id)
    assert payment is not None and student is not None and ecole is not None
    return ReceiptVerificationOut(
        number=receipt.number,
        school_name=ecole.name,
        student_name=f"{student.first_name} {student.last_name}",
        amount=payment.amount,
        issued_at=receipt.issued_at,
        cancelled=receipt.cancelled_at is not None,
    )


@router.post(
    "/cash-closings",
    response_model=CashClosingOut,
    status_code=status.HTTP_201_CREATED,
    summary="Clôturer la caisse d'une date",
)
def create_cash_closing(
    payload: CashClosingCreate,
    request: Request,
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> CashClosing:
    """Calculer les écarts par moyen de paiement ; validation du directeur ensuite."""
    counted = {
        "cash": payload.counted_cash,
        "mobile_money": payload.counted_mobile_money,
        "bank": payload.counted_bank,
        "cheque": payload.counted_cheque,
    }
    expected = expected_amounts_for_date(db, school_id, payload.closing_date)
    differences = {methode: expected[methode] - counted[methode] for methode in counted}
    closing = CashClosing(
        school_id=school_id,
        closing_date=payload.closing_date,
        expected_amounts=expected,
        counted_amounts=counted,
        difference_amounts=differences,
        status=CashClosingStatus.OPEN,
        created_by=cashier.id,
    )
    try:
        db.add(closing)
        db.flush()
        log_audit(
            db,
            action="CASH_CLOSING_CREATED",
            entity="cash_closing",
            entity_id=str(closing.id),
            user_id=cashier.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={"date": payload.closing_date.isoformat(), "differences": differences},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "CASH_CLOSING_EXISTS", "Cette date est déjà clôturée") from exc
    db.refresh(closing)
    return closing


@router.get(
    "/cash-closings",
    response_model=Paginated[CashClosingOut],
    summary="Lister les clôtures de caisse",
)
def list_cash_closings(
    db: DbSession,
    cashier: Casher,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[CashClosingOut]:
    """Clôtures journalières de l'école."""
    resultat = paginate(
        db,
        select(CashClosing)
        .where(CashClosing.school_id == school_id)
        .order_by(CashClosing.closing_date.desc(), CashClosing.id),
        page,
        page_size,
    )
    return cast(Paginated[CashClosingOut], resultat)


@router.post(
    "/cash-closings/{closing_id}/approve",
    response_model=CashClosingOut,
    summary="Valider une clôture de caisse (directeur)",
)
def approve_cash_closing(
    closing_id: UUID,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> CashClosing:
    """Une clôture validée verrouille la journée."""
    closing = _scoped(db, CashClosing, closing_id, school_id, "CASH_CLOSING_NOT_FOUND")
    if closing.status is not CashClosingStatus.OPEN:
        raise ApiError(409, "CASH_CLOSING_ALREADY_APPROVED", "Cette clôture est déjà validée")
    closing.status = CashClosingStatus.APPROVED
    closing.approved_by = director.id
    closing.approved_at = datetime.now(UTC)
    log_audit(
        db,
        action="CASH_CLOSING_APPROVED",
        entity="cash_closing",
        entity_id=str(closing.id),
        user_id=director.id,
        school_id=school_id,
        ip=_client_ip(request),
        before={"status": CashClosingStatus.OPEN.value},
        after={"status": CashClosingStatus.APPROVED.value},
    )
    db.commit()
    db.refresh(closing)
    return closing
