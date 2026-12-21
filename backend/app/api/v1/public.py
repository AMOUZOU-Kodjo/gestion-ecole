"""Routes publiques (inscription démo)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_db
from app.schemas.school import DemoAccountOut, DemoSignupRequest, DemoSignupResponse, SchoolOut
from app.services.demo import create_demo_signup

router = APIRouter(tags=["public"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/public/demo-signup",
    response_model=DemoSignupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un espace démo (30 jours)",
)
def demo_signup(payload: DemoSignupRequest, request: Request, db: DbSession) -> DemoSignupResponse:
    """Créer une école en essai de 30 jours avec les comptes de démonstration."""
    school, accounts, trial_ends_at = create_demo_signup(
        db,
        school_name=payload.school_name,
        school_address=payload.school_address,
        school_phone=payload.school_phone,
        director_name=payload.director_name,
        director_email=payload.director_email,
        director_phone=payload.director_phone,
        password=payload.password,
    )
    director = next(account for account in accounts if account.role.value == "director")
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
        director_identifier=director.identifier,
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
