"""Hachage des mots de passe et jetons JWT."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jwt import PyJWTError

from app.core.config import settings
from app.core.errors import ApiError
from app.models.user import User

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hacher un mot de passe avec Argon2."""
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Vérifier un mot de passe sans fuite d'information."""
    try:
        return _hasher.verify(hashed, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _now() -> datetime:
    return datetime.now(UTC)


def _encode(payload: dict[str, Any]) -> str:
    if not settings.jwt_secret:
        raise RuntimeError("JWT_SECRET doit être défini dans l'environnement")
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def create_access_token(user: User) -> str:
    """Jeton d'accès de courte durée (rôle et école inclus dans les claims)."""
    now = _now()
    return _encode(
        {
            "sub": str(user.id),
            "school_id": str(user.school_id) if user.school_id else None,
            "role": str(user.role),
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=settings.jwt_access_minutes),
            "jti": uuid.uuid4().hex,
        }
    )


def create_refresh_token(user: User) -> tuple[str, datetime]:
    """Jeton de rafraîchissement avec sa date d'expiration."""
    now = _now()
    expires_at = now + timedelta(days=settings.jwt_refresh_days)
    token = _encode(
        {
            "sub": str(user.id),
            "type": "refresh",
            "iat": now,
            "exp": expires_at,
            "jti": uuid.uuid4().hex,
        }
    )
    return token, expires_at


def create_password_reset_token(user: User) -> str:
    """Jeton de réinitialisation valable une heure."""
    now = _now()
    return _encode(
        {
            "sub": str(user.id),
            "type": "password_reset",
            "iat": now,
            "exp": now + timedelta(hours=1),
            "jti": uuid.uuid4().hex,
        }
    )


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    """Décoder et valider un jeton, avec un message d'erreur générique."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "sub", "type"]},
        )
    except (PyJWTError, ValueError) as exc:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré") from exc
    if payload.get("type") != expected_type:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré")
    return payload


def hash_token(token: str) -> str:
    """Empreinte stockée en base pour un jeton de rafraîchissement."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
