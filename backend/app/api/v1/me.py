"""Profil de l'utilisateur connecté."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(tags=["me"])


@router.get("/me", response_model=UserOut, summary="Lire son profil")
def me(user: Annotated[User, Depends(get_current_user)]) -> User:
    """Renvoie l'utilisateur du jeton d'accès."""
    return user
