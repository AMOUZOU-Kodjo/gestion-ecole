"""Recherche d'une ressource strictement rattachée à l'école du jeton."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import ApiError


def get_scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    """Renvoie l'entité ou 404, sans révéler son existence dans une autre école."""
    entity = db.get(model, entity_id)
    if entity is None or entity.school_id != school_id:
        raise ApiError(404, code, "Ressource introuvable")
    return entity
