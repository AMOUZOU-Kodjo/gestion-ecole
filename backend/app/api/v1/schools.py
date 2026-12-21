"""Création d'écoles (super-admin) et configuration de l'école courante."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.pagination import Paginated, paginate
from app.core.roles import SCHOOL_ROLES, Role
from app.models.school import School
from app.models.user import User
from app.schemas.school import SchoolCreate, SchoolOut, SchoolUpdate

router = APIRouter(tags=["schools"])
DbSession = Annotated[Session, Depends(get_db)]
SuperAdmin = Annotated[User, Depends(require_roles(Role.SUPER_ADMIN))]
SchoolUser = Annotated[User, Depends(require_roles(*SCHOOL_ROLES))]
SchoolDirector = Annotated[User, Depends(require_roles(Role.DIRECTOR))]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _own_school(db: Session, user: User) -> School:
    """École du jeton ; un super-admin n'a pas d'école courante."""
    if user.school_id is None:
        raise ApiError(403, "NO_SCHOOL", "Ce compte n'appartient à aucune école")
    school = db.get(School, user.school_id)
    if school is None:
        raise ApiError(404, "SCHOOL_NOT_FOUND", "École introuvable")
    return school


@router.post(
    "/schools",
    response_model=SchoolOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une école",
)
def create_school(
    payload: SchoolCreate,
    request: Request,
    db: DbSession,
    admin: SuperAdmin,
    _writable: WritableSchool,
) -> School:
    """Créer une école (réservé au super-administrateur)."""
    data = payload.model_dump()
    school = School(**data)
    db.add(school)
    db.flush()
    log_audit(
        db,
        action="SCHOOL_CREATED",
        entity="school",
        entity_id=str(school.id),
        user_id=admin.id,
        school_id=school.id,
        ip=_client_ip(request),
        after=data,
    )
    db.commit()
    db.refresh(school)
    return school


@router.get("/schools", response_model=Paginated[SchoolOut], summary="Lister les écoles")
def list_schools(
    db: DbSession,
    admin: SuperAdmin,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[SchoolOut]:
    """Lister les écoles avec pagination."""
    resultat = paginate(db, select(School).order_by(School.name), page, page_size)
    return cast(Paginated[SchoolOut], resultat)


@router.get("/school", response_model=SchoolOut, summary="Lire le profil de son école")
def get_school(db: DbSession, user: SchoolUser) -> School:
    """Profil de l'école de l'utilisateur connecté."""
    return _own_school(db, user)


@router.patch("/school", response_model=SchoolOut, summary="Modifier le profil de son école")
def update_school(
    payload: SchoolUpdate,
    request: Request,
    db: DbSession,
    director: SchoolDirector,
    _writable: WritableSchool,
) -> School:
    """Modifier le profil de l'école (réservé au directeur)."""
    school = _own_school(db, director)
    data = payload.model_dump(exclude_unset=True)
    before = {field: getattr(school, field) for field in data}
    for field, value in data.items():
        setattr(school, field, value)
    log_audit(
        db,
        action="SCHOOL_UPDATED",
        entity="school",
        entity_id=str(school.id),
        user_id=director.id,
        school_id=school.id,
        ip=_client_ip(request),
        before=before,
        after=data,
    )
    db.commit()
    db.refresh(school)
    return school


@router.post(
    "/schools/{school_id}/trial/extend",
    response_model=SchoolOut,
    summary="Prolonger l'essai d'une école de 30 jours",
)
def extend_school_trial(
    school_id: UUID,
    request: Request,
    db: DbSession,
    admin: SuperAdmin,
) -> School:
    """Réactiver/prolonger l'essai (super-admin)."""
    school = db.get(School, school_id)
    if school is None:
        raise ApiError(404, "SCHOOL_NOT_FOUND", "École introuvable")
    now = datetime.now(UTC)
    base = school.trial_ends_at if school.trial_ends_at and school.trial_ends_at > now else now
    before = school.trial_ends_at.isoformat() if school.trial_ends_at else None
    school.trial_ends_at = base + timedelta(days=30)
    log_audit(
        db,
        action="SCHOOL_TRIAL_EXTENDED",
        entity="school",
        entity_id=str(school.id),
        user_id=admin.id,
        school_id=school.id,
        ip=_client_ip(request),
        before={"trial_ends_at": before},
        after={"trial_ends_at": school.trial_ends_at.isoformat()},
    )
    db.commit()
    db.refresh(school)
    return school
