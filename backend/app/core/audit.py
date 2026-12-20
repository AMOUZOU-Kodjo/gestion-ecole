"""Écriture du journal d'audit dans la transaction en cours."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def log_audit(
    db: Session,
    *,
    action: str,
    entity: str,
    user_id: UUID | None = None,
    school_id: UUID | None = None,
    entity_id: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AuditLog:
    """Ajoute une ligne d'audit ; l'appelant reste responsable du commit."""
    entry = AuditLog(
        action=action,
        entity=entity,
        user_id=user_id,
        school_id=school_id,
        entity_id=entity_id,
        before=before,
        after=after,
        ip=ip,
    )
    db.add(entry)
    db.flush()
    return entry
