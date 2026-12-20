"""Routes de santé : une sans base, l'autre réservée au super-admin."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db, require_roles
from app.core.roles import Role
from app.models.user import User

router = APIRouter(tags=["health"])


@router.get("/health", summary="Vérifier que l'API répond")
def health() -> dict[str, str]:
    """Répond sans accès à la base, pour laisser PostgreSQL se mettre en veille."""
    return {"status": "ok", "app": "scolarite", "env": settings.app_env}


@router.get("/health/db", summary="Vérifier la base de données (super-admin)")
def health_db(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_roles(Role.SUPER_ADMIN))],
) -> dict[str, str]:
    """Exécute `SELECT 1` ; nécessite le rôle super_admin."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
