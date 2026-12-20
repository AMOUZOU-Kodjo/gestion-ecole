"""Calculs financiers entiers du jalon M3 (D017)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.structure import DiscountKind, StudentFeeStatus
from app.models.academic import AcademicYear, Classroom
from app.models.fees import Discount, FeeSchedule, FeeScheduleLine, FeeType, StudentFee
from app.models.student import Enrollment


def _ordered_fees(db: Session, enrollment_id: UUID) -> list[StudentFee]:
    """Échéances d'une inscription, de la plus proche à la plus lointaine."""
    return list(
        db.scalars(
            select(StudentFee)
            .where(StudentFee.enrollment_id == enrollment_id)
            .order_by(StudentFee.due_date, StudentFee.id)
        ).all()
    )


def allocate_discount(remaining: list[int], kind: DiscountKind, value: int) -> list[int]:
    """Répartir une remise sans perte ni dépassement, en faveur de la dernière tranche.

    Les montants restent des entiers : on répartit les restes d'arrondi par
    plus forte fraction, la dernière tranche étant prioritaire en cas d'égalité.
    """
    if not remaining:
        return []
    if kind is DiscountKind.AMOUNT:
        total = sum(remaining)
        if value > total:
            raise ApiError(
                400,
                "DISCOUNT_EXCEEDS_BALANCE",
                "La remise dépasse le solde impayé",
            )
        base = [value * montant // total for montant in remaining]
        reste = value - sum(base)
        fractions = [value * montant % total for montant in remaining]
    else:
        total = sum(remaining)
        cible = (total * value + 50) // 100
        base = [montant * value // 100 for montant in remaining]
        reste = cible - sum(base)
        fractions = [montant * value % 100 for montant in remaining]

    priorite = sorted(range(len(remaining)), key=lambda i: (-fractions[i], -i))
    for index in priorite[:reste]:
        base[index] += 1
    return base


def apply_discount(db: Session, discount: Discount) -> list[StudentFee]:
    """Recalculer les échéances impayées après création d'une remise.

    Le montant de référence est toujours la ligne du barème : un recalcul
    (nouvelle génération, changement de remise) ne cumule jamais la remise.
    """
    fees = [
        fee
        for fee in _ordered_fees(db, discount.enrollment_id)
        if fee.status != StudentFeeStatus.CANCELLED
    ]
    line_ids = [fee.fee_schedule_line_id for fee in fees]
    base_amounts = {
        line.id: line.amount
        for line in db.scalars(
            select(FeeScheduleLine).where(FeeScheduleLine.id.in_(line_ids))
        ).all()
    }
    impayees = [
        fee
        for fee in fees
        if fee.status in (StudentFeeStatus.UNPAID, StudentFeeStatus.PARTIAL)
        and base_amounts[fee.fee_schedule_line_id] > fee.amount_paid
    ]
    restes = [base_amounts[fee.fee_schedule_line_id] - fee.amount_paid for fee in impayees]
    parts = allocate_discount(restes, discount.kind, discount.value)
    for fee, part in zip(impayees, parts, strict=True):
        fee.discount_amount = part
        fee.amount_due = base_amounts[fee.fee_schedule_line_id] - part
        _refresh_status(fee)
    return fees


def _refresh_status(fee: StudentFee) -> None:
    """Dériver le statut d'une échéance de ses montants (M4 affinera)."""
    if fee.amount_paid >= fee.amount_due:
        fee.status = StudentFeeStatus.PAID
    elif fee.amount_paid > 0:
        fee.status = StudentFeeStatus.PARTIAL
    else:
        fee.status = StudentFeeStatus.UNPAID


def recalculate_unpaid(
    db: Session, enrollment: Enrollment, school_id: UUID
) -> tuple[int, list[StudentFee]]:
    """Annuler les échéances non payées avant de régénérer sur un nouveau niveau."""
    for fee in _ordered_fees(db, enrollment.id):
        if fee.status is StudentFeeStatus.UNPAID and fee.amount_paid == 0:
            fee.status = StudentFeeStatus.CANCELLED
    db.flush()
    return generate_fees(db, enrollment, school_id)


def generate_fees(
    db: Session, enrollment: Enrollment, school_id: UUID
) -> tuple[int, list[StudentFee]]:
    """Créer les échéances manquantes ; relancer la génération ne duplique rien."""
    year = db.get(AcademicYear, enrollment.academic_year_id)
    if year is None or year.school_id != school_id:
        raise ApiError(404, "YEAR_NOT_FOUND", "Année scolaire introuvable")
    if year.closed_at is not None:
        raise ApiError(409, "YEAR_CLOSED", "Cette année scolaire est clôturée")
    classroom = db.get(Classroom, enrollment.classroom_id)
    if classroom is None or classroom.school_id != school_id:
        raise ApiError(404, "CLASSROOM_NOT_FOUND", "Classe introuvable")

    schedules = list(
        db.scalars(
            select(FeeSchedule).where(
                FeeSchedule.school_id == school_id,
                FeeSchedule.academic_year_id == year.id,
                FeeSchedule.level_id == classroom.level_id,
            )
        ).all()
    )
    if not schedules:
        raise ApiError(404, "FEE_SCHEDULE_NOT_FOUND", "Aucun barème pour ce niveau et cette année")
    schedule_ids = [schedule.id for schedule in schedules]
    lines = list(
        db.scalars(
            select(FeeScheduleLine)
            .where(FeeScheduleLine.fee_schedule_id.in_(schedule_ids))
            .order_by(FeeScheduleLine.due_date, FeeScheduleLine.rank, FeeScheduleLine.id)
        ).all()
    )
    types = {
        item.id: item
        for item in db.scalars(
            select(FeeType).where(FeeType.id.in_([s.fee_type_id for s in schedules]))
        ).all()
    }
    schedule_by_id = {schedule.id: schedule for schedule in schedules}
    existants = {
        fee.fee_schedule_line_id: fee
        for fee in db.scalars(
            select(StudentFee).where(StudentFee.enrollment_id == enrollment.id)
        ).all()
    }

    created = 0
    for line in lines:
        if line.id in existants:
            continue
        schedule = schedule_by_id[line.fee_schedule_id]
        fee_type = types[schedule.fee_type_id]
        fee = StudentFee(
            school_id=school_id,
            enrollment_id=enrollment.id,
            fee_type_id=schedule.fee_type_id,
            fee_schedule_line_id=line.id,
            label=f"{fee_type.name} - tranche {line.rank + 1}",
            due_date=line.due_date,
            amount_due=line.amount,
            discount_amount=0,
            amount_paid=0,
            status=StudentFeeStatus.UNPAID,
        )
        db.add(fee)
        existants[line.id] = fee
        created += 1
    db.flush()

    discount = db.scalar(select(Discount).where(Discount.enrollment_id == enrollment.id))
    if discount is not None:
        apply_discount(db, discount)
    fees = _ordered_fees(db, enrollment.id)
    return created, fees
