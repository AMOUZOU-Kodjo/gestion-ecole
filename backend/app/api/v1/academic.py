"""Années scolaires, périodes, niveaux et classes."""

from datetime import UTC, datetime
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
from app.core.scoping import get_scoped
from app.core.structure import STRUCTURE_MANAGERS
from app.models.academic import AcademicYear, Classroom, Level, Term
from app.models.user import User
from app.schemas.academic import (
    AcademicYearCreate,
    AcademicYearOut,
    AcademicYearUpdate,
    ClassroomCreate,
    ClassroomOut,
    LevelCreate,
    LevelOut,
    TermCreate,
    TermOut,
)

router = APIRouter(tags=["structure"])
DbSession = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_roles(*STRUCTURE_MANAGERS))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    """Résolveur local avec un code d'erreur par ressource."""
    return get_scoped(db, model, entity_id, school_id, code)


@router.post(
    "/academic-years",
    response_model=AcademicYearOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une année scolaire",
)
def create_academic_year(
    payload: AcademicYearCreate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> AcademicYear:
    """Créer une année scolaire dans l'école du jeton."""
    year = AcademicYear(school_id=school_id, **payload.model_dump())
    if year.is_current:
        for current in db.scalars(
            select(AcademicYear).where(
                AcademicYear.school_id == school_id, AcademicYear.is_current.is_(True)
            )
        ).all():
            current.is_current = False
    try:
        db.add(year)
        db.flush()
        log_audit(
            db,
            action="ACADEMIC_YEAR_CREATED",
            entity="academic_year",
            entity_id=str(year.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after=payload.model_dump(mode="json"),
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "YEAR_EXISTS", "Cette année scolaire existe déjà") from exc
    db.refresh(year)
    return year


@router.get(
    "/academic-years",
    response_model=Paginated[AcademicYearOut],
    summary="Lister les années scolaires",
)
def list_academic_years(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[AcademicYearOut]:
    """Lister les années de l'école, de la plus récente à la plus ancienne."""
    statement = (
        select(AcademicYear)
        .where(AcademicYear.school_id == school_id)
        .order_by(AcademicYear.start_date.desc(), AcademicYear.id)
    )
    resultat = paginate(db, statement, page, page_size)
    return cast(Paginated[AcademicYearOut], resultat)


@router.patch(
    "/academic-years/{year_id}",
    response_model=AcademicYearOut,
    summary="Modifier une année scolaire",
)
def update_academic_year(
    year_id: UUID,
    payload: AcademicYearUpdate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> AcademicYear:
    """Modifier le libellé, les dates ou le caractère courant."""
    year = _scoped(db, AcademicYear, year_id, school_id, "YEAR_NOT_FOUND")
    if year.closed_at is not None:
        raise ApiError(409, "YEAR_CLOSED", "Cette année scolaire est clôturée")
    data = payload.model_dump(exclude_unset=True)
    before = {field: getattr(year, field) for field in data}
    if data.get("is_current") is True:
        for current in db.scalars(
            select(AcademicYear).where(
                AcademicYear.school_id == school_id,
                AcademicYear.is_current.is_(True),
                AcademicYear.id != year.id,
            )
        ).all():
            current.is_current = False
    for field, value in data.items():
        setattr(year, field, value)
    log_audit(
        db,
        action="ACADEMIC_YEAR_UPDATED",
        entity="academic_year",
        entity_id=str(year.id),
        user_id=manager.id,
        school_id=school_id,
        ip=_client_ip(request),
        before=before,
        after=data,
    )
    db.commit()
    db.refresh(year)
    return year


@router.post(
    "/academic-years/{year_id}/close",
    response_model=AcademicYearOut,
    summary="Clôturer une année scolaire",
)
def close_academic_year(
    year_id: UUID,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> AcademicYear:
    """Fermer l'année logiquement, sans supprimer ses données."""
    year = _scoped(db, AcademicYear, year_id, school_id, "YEAR_NOT_FOUND")
    if year.closed_at is None:
        year.closed_at = datetime.now(UTC)
        year.is_current = False
        log_audit(
            db,
            action="ACADEMIC_YEAR_CLOSED",
            entity="academic_year",
            entity_id=str(year.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={"closed": True},
        )
        db.commit()
    db.refresh(year)
    return year


@router.post(
    "/terms",
    response_model=TermOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une période",
)
def create_term(payload: TermCreate, db: DbSession, manager: Manager, school_id: SchoolId) -> Term:
    """Créer une période dans une année de l'école."""
    _scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    term = Term(school_id=school_id, **payload.model_dump())
    try:
        db.add(term)
        db.flush()
        log_audit(
            db,
            action="TERM_CREATED",
            entity="term",
            entity_id=str(term.id),
            user_id=manager.id,
            school_id=school_id,
            after={"name": term.name},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "TERM_EXISTS", "Cette période existe déjà") from exc
    db.refresh(term)
    return term


@router.get("/terms", response_model=Paginated[TermOut], summary="Lister les périodes")
def list_terms(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    academic_year_id: UUID | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[TermOut]:
    """Lister les périodes, éventuellement filtrées par année."""
    statement = select(Term).where(Term.school_id == school_id)
    if academic_year_id is not None:
        statement = statement.where(Term.academic_year_id == academic_year_id)
    resultat = paginate(db, statement.order_by(Term.start_date, Term.id), page, page_size)
    return cast(Paginated[TermOut], resultat)


@router.post(
    "/levels",
    response_model=LevelOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un niveau",
)
def create_level(
    payload: LevelCreate,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Level:
    """Créer un niveau dans l'école."""
    level = Level(school_id=school_id, **payload.model_dump())
    try:
        db.add(level)
        db.flush()
        log_audit(
            db,
            action="LEVEL_CREATED",
            entity="level",
            entity_id=str(level.id),
            user_id=manager.id,
            school_id=school_id,
            after={"name": level.name},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "LEVEL_EXISTS", "Ce niveau existe déjà") from exc
    db.refresh(level)
    return level


@router.get("/levels", response_model=Paginated[LevelOut], summary="Lister les niveaux")
def list_levels(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[LevelOut]:
    """Lister les niveaux dans leur ordre pédagogique."""
    statement = select(Level).where(Level.school_id == school_id).order_by(Level.position, Level.id)
    resultat = paginate(db, statement, page, page_size)
    return cast(Paginated[LevelOut], resultat)


@router.post(
    "/classrooms",
    response_model=ClassroomOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une classe",
)
def create_classroom(
    payload: ClassroomCreate,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Classroom:
    """Créer une classe rattachée à une année et à un niveau."""
    _scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    _scoped(db, Level, payload.level_id, school_id, "LEVEL_NOT_FOUND")
    classroom = Classroom(school_id=school_id, **payload.model_dump())
    try:
        db.add(classroom)
        db.flush()
        log_audit(
            db,
            action="CLASSROOM_CREATED",
            entity="classroom",
            entity_id=str(classroom.id),
            user_id=manager.id,
            school_id=school_id,
            after={"name": classroom.name},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "CLASSROOM_EXISTS", "Cette classe existe déjà") from exc
    db.refresh(classroom)
    return classroom


@router.get("/classrooms", response_model=Paginated[ClassroomOut], summary="Lister les classes")
def list_classrooms(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    academic_year_id: UUID | None = None,
    level_id: UUID | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[ClassroomOut]:
    """Lister les classes avec filtres année et niveau."""
    statement = select(Classroom).where(Classroom.school_id == school_id)
    if academic_year_id is not None:
        statement = statement.where(Classroom.academic_year_id == academic_year_id)
    if level_id is not None:
        statement = statement.where(Classroom.level_id == level_id)
    resultat = paginate(db, statement.order_by(Classroom.name, Classroom.id), page, page_size)
    return cast(Paginated[ClassroomOut], resultat)
