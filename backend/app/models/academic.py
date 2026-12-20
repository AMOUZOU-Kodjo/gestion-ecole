"""Années scolaires, périodes, niveaux et classes."""

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class AcademicYear(Base, TimestampMixin, SchoolScopedMixin):
    """Une année scolaire, fermée logiquement et jamais supprimée."""

    __tablename__ = "academic_year"
    __table_args__ = (UniqueConstraint("school_id", "label", name="uq_academic_year_school_label"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    label: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Term(Base, TimestampMixin, SchoolScopedMixin):
    """Période (trimestre, semestre) d'une année scolaire."""

    __tablename__ = "term"
    __table_args__ = (UniqueConstraint("academic_year_id", "name", name="uq_term_year_name"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)


class Level(Base, TimestampMixin, SchoolScopedMixin):
    """Niveau ou cycle, indépendant de l'année scolaire."""

    __tablename__ = "level"
    __table_args__ = (
        UniqueConstraint("school_id", "name", name="uq_level_school_name"),
        UniqueConstraint("school_id", "position", name="uq_level_school_position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class Classroom(Base, TimestampMixin, SchoolScopedMixin):
    """Classe d'une année scolaire et d'un niveau."""

    __tablename__ = "classroom"
    __table_args__ = (
        UniqueConstraint(
            "academic_year_id", "level_id", "name", name="uq_classroom_year_level_name"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    level_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("level.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
