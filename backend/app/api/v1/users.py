"""Gestion des utilisateurs de l'école courante (réservé au directeur)."""

from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.pagination import Paginated, paginate
from app.core.roles import Role
from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])
DbSession = Annotated[Session, Depends(get_db)]
Director = Annotated[User, Depends(require_roles(Role.DIRECTOR))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _scoped_user(db: Session, user_id: UUID, school_id: UUID) -> User:
    """404 pour une ressource d'une autre école (aucune fuite d'existence)."""
    user = db.get(User, user_id)
    if user is None or user.school_id != school_id:
        raise ApiError(404, "USER_NOT_FOUND", "Utilisateur introuvable")
    return user


@router.post(
    "",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un utilisateur",
)
def create_user(
    payload: UserCreate,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> User:
    """Créer un utilisateur dans l'école du jeton."""
    if payload.role is Role.SUPER_ADMIN:
        raise ApiError(403, "FORBIDDEN", "Un directeur ne peut pas créer de super-administrateur")
    user = User(
        school_id=school_id,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    try:
        db.add(user)
        db.flush()
        log_audit(
            db,
            action="USER_CREATED",
            entity="user",
            entity_id=str(user.id),
            user_id=director.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={"email": user.email, "phone": user.phone, "role": str(user.role)},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(
            409, "USER_EXISTS", "Un compte utilise déjà cet e-mail ou ce téléphone"
        ) from exc
    db.refresh(user)
    return user


@router.get("", response_model=Paginated[UserOut], summary="Lister les utilisateurs")
def list_users(
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[UserOut]:
    """Lister uniquement les utilisateurs de l'école du jeton."""
    statement = select(User).where(User.school_id == school_id).order_by(User.created_at, User.id)
    resultat = paginate(db, statement, page, page_size)
    return cast(Paginated[UserOut], resultat)


@router.get("/{user_id}", response_model=UserOut, summary="Lire un utilisateur")
def get_user(user_id: UUID, db: DbSession, director: Director, school_id: SchoolId) -> User:
    """Détail d'un utilisateur de l'école courante."""
    return _scoped_user(db, user_id, school_id)


@router.patch("/{user_id}", response_model=UserOut, summary="Modifier un utilisateur")
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> User:
    """Modifier un utilisateur de l'école courante."""
    user = _scoped_user(db, user_id, school_id)
    if payload.role is Role.SUPER_ADMIN:
        raise ApiError(403, "FORBIDDEN", "Impossible d'attribuer le rôle super-admin")
    data = payload.model_dump(exclude_unset=True)
    password = data.pop("password", None)
    before = {
        field: getattr(user, field) if field != "password" else None
        for field in list(data) + (["password"] if password else [])
    }
    for field, value in data.items():
        setattr(user, field, value)
    if password:
        user.password_hash = hash_password(password)
        user.reset_token_jti = None
    try:
        log_audit(
            db,
            action="USER_UPDATED",
            entity="user",
            entity_id=str(user.id),
            user_id=director.id,
            school_id=school_id,
            ip=_client_ip(request),
            before=before,
            after={**data, **({"password": "***"} if password else {})},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(
            409, "USER_EXISTS", "Un compte utilise déjà cet e-mail ou ce téléphone"
        ) from exc
    db.refresh(user)
    return user


@router.delete(
    "/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Désactiver un utilisateur"
)
def deactivate_user(
    user_id: UUID,
    request: Request,
    db: DbSession,
    director: Director,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Response:
    """Désactiver un compte, sans suppression physique."""
    user = _scoped_user(db, user_id, school_id)
    user.is_active = False
    log_audit(
        db,
        action="USER_DEACTIVATED",
        entity="user",
        entity_id=str(user.id),
        user_id=director.id,
        school_id=school_id,
        ip=_client_ip(request),
        before={"is_active": True},
        after={"is_active": False},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
