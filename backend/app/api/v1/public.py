"""Routes publiques (inscription démo)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.deps import get_db
from app.core.rate_limit import LoginRateLimiter
from app.core.roles import Role
from app.core.security import create_access_token, create_refresh_token, hash_token
from app.models.refresh_token import RefreshToken
from app.schemas.auth import TokenResponse
from app.schemas.school import DemoAccountOut, DemoSignupRequest, DemoSignupResponse, SchoolOut
from app.services.demo import create_demo_signup, create_instant_demo

router = APIRouter(tags=["public"])
DbSession = Annotated[Session, Depends(get_db)]
REFRESH_COOKIE = "refresh_token"
REFRESH_PATH = "/api/v1/auth"
demo_instant_limiter = LoginRateLimiter(max_attempts=10, window_seconds=600)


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


@router.post(
    "/public/demo-signup",
    response_model=DemoSignupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un espace démo (30 jours)",
)
def demo_signup(payload: DemoSignupRequest, request: Request, db: DbSession) -> DemoSignupResponse:
    """Créer une école en essai de 30 jours avec les comptes de démonstration."""
    school, director, accounts, trial_ends_at = create_demo_signup(
        db,
        school_name=payload.school_name,
        school_address=payload.school_address,
        school_phone=payload.school_phone,
        director_name=payload.director_name,
        director_email=payload.director_email,
        director_phone=payload.director_phone,
        password=payload.password,
    )
    log_audit(
        db,
        action="DEMO_SIGNUP",
        entity="school",
        entity_id=str(school.id),
        school_id=school.id,
        ip=request.client.host if request.client else "inconnu",
        after={"school_name": school.name, "trial_ends_at": trial_ends_at.isoformat()},
    )
    db.commit()
    db.refresh(school)
    return DemoSignupResponse(
        school=SchoolOut.model_validate(school),
        trial_ends_at=trial_ends_at,
        director_identifier=director.email or director.phone or "",
        demo_accounts=[
            DemoAccountOut(
                role=account.role.value,
                full_name=account.full_name,
                identifier=account.identifier,
                password=account.password,
            )
            for account in accounts
        ],
    )


@router.post(
    "/public/demo-instant",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ouvrir une démo instantanée",
)
def demo_instant(
    request: Request,
    response: Response,
    db: DbSession,
    role: str = "director",
) -> TokenResponse:
    """Créer/réutiliser une école démo one-click et connecter le rôle demandé."""
    ip = _client_ip(request)
    demo_instant_limiter.check(ip, "demo-instant")
    demo_instant_limiter.record_failure(ip, "demo-instant")
    from app.core.errors import ApiError

    allowed = {
        Role.DIRECTOR,
        Role.ACCOUNTANT,
        Role.SECRETARY,
        Role.TEACHER,
        Role.PARENT,
        Role.STUDENT,
    }
    try:
        role_enum = Role(role)
    except ValueError as exc:
        raise ApiError(422, "INVALID_ROLE", "Rôle de démo invalide.") from exc
    if role_enum not in allowed:
        raise ApiError(422, "INVALID_ROLE", "Rôle de démo invalide.")
    school, user, trial_ends_at = create_instant_demo(db, role=role_enum)
    access = create_access_token(user)
    refresh, expires_at = create_refresh_token(user)
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(refresh), expires_at=expires_at))
    user.last_login_at = datetime.now(UTC)
    log_audit(
        db,
        action="DEMO_INSTANT",
        entity="school",
        entity_id=str(school.id),
        user_id=user.id,
        school_id=school.id,
        ip=ip,
        after={
            "school_name": school.name,
            "trial_ends_at": trial_ends_at.isoformat(),
            "role": role_enum.value,
        },
    )
    db.commit()
    _set_refresh_cookie(response, refresh)
    return TokenResponse(access_token=access, expires_in=settings.jwt_access_minutes * 60)
