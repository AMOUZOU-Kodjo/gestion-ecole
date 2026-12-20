"""Création d'écoles (super-admin) et configuration de l'école courante."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_db, require_roles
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
    payload: SchoolCreate, request: Request, db: DbSession, admin: SuperAdmin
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
    payload: SchoolUpdate, request: Request, db: DbSession, director: SchoolDirector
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
