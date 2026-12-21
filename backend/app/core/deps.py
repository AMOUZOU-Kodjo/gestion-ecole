"""Dépendances d'authentification et de contrôle d'accès."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.roles import Role
from app.core.security import decode_token
from app.db.session import get_db
from app.models.school import School
from app.models.user import User

__all__ = ["current_school_id", "get_current_user", "get_db", "require_roles"]

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Extraire l'utilisateur du jeton Bearer ; refus par défaut."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(401, "AUTHENTICATION_REQUIRED", "Authentification requise")
    payload = decode_token(credentials.credentials, "access")
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré") from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré")
    return user


def require_roles(*roles: Role) -> Callable[..., User]:
    """Dépendance : seuls les rôles listés peuvent accéder à la route."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ApiError(403, "FORBIDDEN", "Accès refusé pour ce rôle")
        return user

    return dependency


def current_school_id(user: User = Depends(get_current_user)) -> UUID:
    """Identifiant de l'école du jeton, jamais lu dans le corps de requête."""
    if user.school_id is None:
        raise ApiError(403, "NO_SCHOOL", "Ce compte n'appartient à aucune école")
    return user.school_id


def require_writable_school(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> User:
    """Refuser les écritures quand l'essai de l'école est expiré (lecture seule)."""
    if user.school_id is None:
        return user
    school = db.get(School, user.school_id)
    if school is None:
        raise ApiError(404, "SCHOOL_NOT_FOUND", "École introuvable")
    if school.trial_ends_at is not None and school.trial_ends_at <= datetime.now(UTC):
        raise ApiError(
            403,
            "TRIAL_EXPIRED",
            "La période d'essai est terminée. Le compte est en lecture seule.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
SchoolId = Annotated[UUID, Depends(current_school_id)]
DbSession = Annotated[Session, Depends(get_db)]
