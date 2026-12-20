"""Aides pour les tests HTTP."""

from app.core.security import create_access_token
from app.models.user import User


def auth_headers(user: User) -> dict[str, str]:
    """En-tête Bearer pour l'utilisateur donné."""
    return {"Authorization": f"Bearer {create_access_token(user)}"}
