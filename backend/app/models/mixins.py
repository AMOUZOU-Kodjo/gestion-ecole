"""Colonnes partagées par les modèles métier."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column


def utcnow() -> datetime:
    """Horodatage UTC courant."""
    return datetime.now(UTC)


class TimestampMixin:
    """Dates de création et de modification, en UTC."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class SchoolScopedMixin:
    """Rattachement obligatoire à une école pour toute donnée métier."""

    school_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("school.id", ondelete="RESTRICT"), nullable=False, index=True
    )
