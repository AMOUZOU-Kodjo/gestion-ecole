"""Authentification, rafraîchissement et réinitialisation du mot de passe."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.deps import get_current_user
from app.core.errors import ApiError
from app.core.rate_limit import login_limiter
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.session import get_db
from app.integrations.email import send_password_reset
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    PasswordForgotRequest,
    PasswordResetRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])
REFRESH_COOKIE = "refresh_token"
REFRESH_PATH = "/api/v1/auth"
DbSession = Annotated[Session, Depends(get_db)]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
        max_age=settings.jwt_refresh_days * 86400,
        path=REFRESH_PATH,
        domain=settings.cookie_domain or None,
    )


def _token_response(user: User) -> tuple[TokenResponse, str, datetime]:
    access = create_access_token(user)
    refresh, expires_at = create_refresh_token(user)
    return (
        TokenResponse(access_token=access, expires_in=settings.jwt_access_minutes * 60),
        refresh,
        expires_at,
    )


@router.post("/login", response_model=TokenResponse, summary="Se connecter")
def login(
    payload: LoginRequest, response: Response, request: Request, db: DbSession
) -> TokenResponse:
    """Connecter un utilisateur par e-mail ou téléphone."""
    identifier = payload.identifier.strip()
    ip = _client_ip(request)
    login_limiter.check(ip, identifier)

    user = db.scalar(select(User).where(or_(User.email == identifier, User.phone == identifier)))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        login_limiter.record_failure(ip, identifier)
        raise ApiError(401, "INVALID_CREDENTIALS", "Identifiants incorrects")

    login_limiter.clear(ip, identifier)
    tokens, refresh, expires_at = _token_response(user)
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(refresh), expires_at=expires_at))
    user.last_login_at = datetime.now(UTC)
    log_audit(
        db,
        action="LOGIN",
        entity="user",
        entity_id=str(user.id),
        user_id=user.id,
        school_id=user.school_id,
        ip=ip,
        after={"result": "success"},
    )
    db.commit()
    _set_refresh_cookie(response, refresh)
    return tokens


@router.post("/refresh", response_model=TokenResponse, summary="Rafraîchir le jeton")
def refresh(request: Request, response: Response, db: DbSession) -> TokenResponse:
    """Faire tourner le jeton de rafraîchissement (l'ancien devient invalide)."""
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise ApiError(401, "AUTHENTICATION_REQUIRED", "Jeton de rafraîchissement absent")
    claims = decode_token(token, "refresh")
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(token)))
    now = datetime.now(UTC)
    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré")
    user = db.get(User, UUID(str(claims["sub"])))
    if user is None or not user.is_active:
        raise ApiError(401, "INVALID_TOKEN", "Jeton invalide ou expiré")

    stored.revoked_at = now
    tokens, new_refresh, expires_at = _token_response(user)
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(new_refresh), expires_at=expires_at))
    db.commit()
    _set_refresh_cookie(response, new_refresh)
    return tokens


@router.post("/logout", response_model=MessageResponse, summary="Se déconnecter")
def logout(
    request: Request,
    response: Response,
    db: DbSession,
    user: Annotated[User, Depends(get_current_user)],
) -> MessageResponse:
    """Révoquer le jeton de rafraîchissement courant."""
    token = request.cookies.get(REFRESH_COOKIE)
    if token:
        stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(token)))
        if stored is not None and stored.user_id == user.id:
            stored.revoked_at = datetime.now(UTC)
    log_audit(
        db,
        action="LOGOUT",
        entity="user",
        entity_id=str(user.id),
        user_id=user.id,
        school_id=user.school_id,
        ip=_client_ip(request),
    )
    db.commit()
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH, domain=settings.cookie_domain or None)
    return MessageResponse(message="Déconnecté")


@router.post(
    "/password/forgot",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Demander la réinitialisation du mot de passe",
)
def password_forgot(
    payload: PasswordForgotRequest,
    background: BackgroundTasks,
    request: Request,
    db: DbSession,
) -> MessageResponse:
    """Répond toujours de la même façon, que le compte existe ou non."""
    identifier = payload.identifier.strip()
    user = db.scalar(select(User).where(or_(User.email == identifier, User.phone == identifier)))
    if user is not None and user.email:
        token = create_password_reset_token(user)
        background.add_task(send_password_reset, user.email, token)
        log_audit(
            db,
            action="PASSWORD_FORGOT",
            entity="user",
            entity_id=str(user.id),
            user_id=user.id,
            school_id=user.school_id,
            ip=_client_ip(request),
            after={"email_sent": True},
        )
        db.commit()
    return MessageResponse(message="Si ce compte existe, un e-mail a été envoyé.")


@router.post(
    "/password/reset", response_model=MessageResponse, summary="Réinitialiser le mot de passe"
)
def password_reset(payload: PasswordResetRequest, db: DbSession) -> MessageResponse:
    """Appliquer le nouveau mot de passe et révoquer les rafraîchissements."""
    claims = decode_token(payload.token, "password_reset")
    user = db.get(User, UUID(str(claims["sub"])))
    if user is None or not user.is_active:
        raise ApiError(400, "INVALID_RESET_TOKEN", "Lien de réinitialisation invalide")
    jti = str(claims["jti"])
    if user.reset_token_jti == jti:
        raise ApiError(400, "INVALID_RESET_TOKEN", "Lien de réinitialisation déjà utilisé")
    if user.password_changed_at.timestamp() > float(claims["iat"]) + 1:
        raise ApiError(400, "INVALID_RESET_TOKEN", "Lien de réinitialisation invalide")

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password)
    user.password_changed_at = now
    user.reset_token_jti = jti
    tokens = db.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
    ).all()
    for token_row in tokens:
        token_row.revoked_at = now
    log_audit(
        db,
        action="PASSWORD_RESET",
        entity="user",
        entity_id=str(user.id),
        user_id=user.id,
        school_id=user.school_id,
        after={"password_changed": True},
    )
    db.commit()
    return MessageResponse(message="Mot de passe mis à jour")
