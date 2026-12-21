"""Frais, barèmes, échéances et remises (jalon M3)."""

from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.pagination import Paginated, paginate
from app.core.roles import Role
from app.core.scoping import get_scoped
from app.core.structure import STRUCTURE_MANAGERS
from app.models.academic import AcademicYear, Level
from app.models.fees import Discount, FeeSchedule, FeeScheduleLine, FeeType, StudentFee
from app.models.student import Enrollment
from app.models.user import User
from app.schemas.fees import (
    DiscountCreate,
    DiscountOut,
    FeeGenerationReport,
    FeeScheduleCreate,
    FeeScheduleLineOut,
    FeeScheduleOut,
    FeeTypeCreate,
    FeeTypeOut,
    StudentFeeOut,
)
from app.services.fees import apply_discount, generate_fees

router = APIRouter(tags=["fees"])
DbSession = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_roles(*STRUCTURE_MANAGERS))]
Director = Annotated[User, Depends(require_roles(Role.DIRECTOR))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    return get_scoped(db, model, entity_id, school_id, code)


@router.post(
    "/fee-types",
    response_model=FeeTypeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un type de frais",
)
def create_fee_type(
    payload: FeeTypeCreate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> FeeType:
    """Créer un type de frais propre à l'école du jeton."""
    fee_type = FeeType(school_id=school_id, **payload.model_dump())
    try:
        db.add(fee_type)
        db.flush()
        log_audit(
            db,
            action="FEE_TYPE_CREATED",
            entity="fee_type",
            entity_id=str(fee_type.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after=payload.model_dump(mode="json"),
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "FEE_TYPE_EXISTS", "Ce code de frais existe déjà") from exc
    db.refresh(fee_type)
    return fee_type


@router.get(
    "/fee-types",
    response_model=Paginated[FeeTypeOut],
    summary="Lister les types de frais",
)
def list_fee_types(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[FeeTypeOut]:
    """Types de frais de l'école, par code."""
    statement = (
        select(FeeType).where(FeeType.school_id == school_id).order_by(FeeType.code, FeeType.id)
    )
    return cast(Paginated[FeeTypeOut], paginate(db, statement, page, page_size))


def _schedule_out(db: Session, schedule: FeeSchedule) -> FeeScheduleOut:
    lines = list(
        db.scalars(
            select(FeeScheduleLine)
            .where(FeeScheduleLine.fee_schedule_id == schedule.id)
            .order_by(FeeScheduleLine.rank, FeeScheduleLine.id)
        ).all()
    )
    return FeeScheduleOut(
        id=schedule.id,
        school_id=schedule.school_id,
        academic_year_id=schedule.academic_year_id,
        level_id=schedule.level_id,
        fee_type_id=schedule.fee_type_id,
        total_amount=schedule.total_amount,
        lines=[FeeScheduleLineOut.model_validate(line) for line in lines],
    )


@router.post(
    "/fee-schedules",
    response_model=FeeScheduleOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un barème",
)
def create_fee_schedule(
    payload: FeeScheduleCreate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> FeeScheduleOut:
    """Créer un barème ; le total doit être la somme des tranches (D017)."""
    year = _scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    if year.closed_at is not None:
        raise ApiError(409, "YEAR_CLOSED", "Cette année scolaire est clôturée")
    _scoped(db, Level, payload.level_id, school_id, "LEVEL_NOT_FOUND")
    _scoped(db, FeeType, payload.fee_type_id, school_id, "FEE_TYPE_NOT_FOUND")

    schedule = FeeSchedule(
        school_id=school_id,
        academic_year_id=year.id,
        level_id=payload.level_id,
        fee_type_id=payload.fee_type_id,
        total_amount=payload.total_amount,
    )
    try:
        db.add(schedule)
        db.flush()
        for line in payload.lines:
            db.add(
                FeeScheduleLine(
                    school_id=school_id,
                    fee_schedule_id=schedule.id,
                    **line.model_dump(),
                )
            )
        log_audit(
            db,
            action="FEE_SCHEDULE_CREATED",
            entity="fee_schedule",
            entity_id=str(schedule.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after=payload.model_dump(mode="json"),
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "FEE_SCHEDULE_EXISTS", "Ce barème existe déjà") from exc
    db.refresh(schedule)
    return _schedule_out(db, schedule)


@router.get(
    "/fee-schedules",
    response_model=Paginated[FeeScheduleOut],
    summary="Lister les barèmes",
)
def list_fee_schedules(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[FeeScheduleOut]:
    """Barèmes de l'école avec leurs tranches."""
    resultat = paginate(
        db,
        select(FeeSchedule)
        .where(FeeSchedule.school_id == school_id)
        .order_by(FeeSchedule.created_at, FeeSchedule.id),
        page,
        page_size,
    )
    return Paginated(
        items=[_schedule_out(db, schedule) for schedule in resultat.items],
        total=resultat.total,
        page=resultat.page,
        page_size=resultat.page_size,
    )


@router.get(
    "/fee-schedules/{schedule_id}",
    response_model=FeeScheduleOut,
    summary="Lire un barème",
)
def get_fee_schedule(
    schedule_id: UUID,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
) -> FeeScheduleOut:
    """Détail d'un barème de l'école."""
    schedule = _scoped(db, FeeSchedule, schedule_id, school_id, "FEE_SCHEDULE_NOT_FOUND")
    return _schedule_out(db, schedule)


@router.post(
    "/enrollments/{enrollment_id}/generate-fees",
    response_model=FeeGenerationReport,
    summary="Générer les échéances d'une inscription",
)
def generate_enrollment_fees(
    enrollment_id: UUID,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> FeeGenerationReport:
    """Génération idempotente : un second appel ne crée aucun doublon."""
    enrollment = _scoped(db, Enrollment, enrollment_id, school_id, "ENROLLMENT_NOT_FOUND")
    created, fees = generate_fees(db, enrollment, school_id)
    log_audit(
        db,
        action="FEES_GENERATED",
        entity="enrollment",
        entity_id=str(enrollment.id),
        user_id=manager.id,
        school_id=school_id,
        ip=_client_ip(request),
        after={"created": created, "total": len(fees)},
    )
    db.commit()
    return FeeGenerationReport(
        created=created,
        total=len(fees),
        fees=[StudentFeeOut.model_validate(fee) for fee in fees],
    )


@router.get(
    "/enrollments/{enrollment_id}/fees",
    response_model=Paginated[StudentFeeOut],
    summary="Lister les échéances d'une inscription",
)
def list_enrollment_fees(
    enrollment_id: UUID,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[StudentFeeOut]:
    """Échéances de l'inscription, dans la limite de l'école du jeton."""
    enrollment = _scoped(db, Enrollment, enrollment_id, school_id, "ENROLLMENT_NOT_FOUND")
    resultat = paginate(
        db,
        select(StudentFee)
        .where(StudentFee.enrollment_id == enrollment.id)
        .order_by(StudentFee.due_date, StudentFee.id),
        page,
        page_size,
    )
    return cast(Paginated[StudentFeeOut], resultat)


@router.post(
    "/enrollments/{enrollment_id}/discounts",
    response_model=DiscountOut,
    status_code=status.HTTP_201_CREATED,
    summary="Accorder une remise (directeur)",
)
def create_discount(
    enrollment_id: UUID,
    payload: DiscountCreate,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Discount:
    """Remise motivée, répartie sur les échéances impayées (D017/D019)."""
    enrollment = _scoped(db, Enrollment, enrollment_id, school_id, "ENROLLMENT_NOT_FOUND")
    if db.scalar(select(Discount).where(Discount.enrollment_id == enrollment.id)) is not None:
        raise ApiError(409, "DISCOUNT_EXISTS", "Cette inscription a déjà une remise")
    discount = Discount(
        school_id=school_id,
        enrollment_id=enrollment.id,
        approved_by=director.id,
        **payload.model_dump(),
    )
    db.add(discount)
    db.flush()
    fees = apply_discount(db, discount)
    log_audit(
        db,
        action="DISCOUNT_CREATED",
        entity="discount",
        entity_id=str(discount.id),
        user_id=director.id,
        school_id=school_id,
        ip=_client_ip(request),
        after={**payload.model_dump(mode="json"), "fees": len(fees)},
    )
    db.commit()
    db.refresh(discount)
    return discount


@router.get(
    "/enrollments/{enrollment_id}/discounts",
    response_model=Paginated[DiscountOut],
    summary="Lister les remises d'une inscription",
)
def list_discounts(
    enrollment_id: UUID,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[DiscountOut]:
    """Remises de l'inscription, dans la limite de l'école du jeton."""
    enrollment = _scoped(db, Enrollment, enrollment_id, school_id, "ENROLLMENT_NOT_FOUND")
    resultat = paginate(
        db,
        select(Discount)
        .where(Discount.enrollment_id == enrollment.id)
        .order_by(Discount.created_at, Discount.id),
        page,
        page_size,
    )
    return cast(Paginated[DiscountOut], resultat)
