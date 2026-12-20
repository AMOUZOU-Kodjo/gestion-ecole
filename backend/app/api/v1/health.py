"""Route de santé : elle ne touche ni à l'authentification ni à la base."""

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health", summary="Vérifier que l'API répond")
def health() -> dict[str, str]:
    """Répond sans accès à la base, pour laisser PostgreSQL se mettre en veille."""
    return {"status": "ok", "app": "scolarite", "env": settings.app_env}
