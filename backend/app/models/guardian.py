"""Parents/tuteurs et leurs liens avec les élèves."""

import uuid

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class Guardian(Base, TimestampMixin, SchoolScopedMixin):
    """Parent ou tuteur ; un même compte peut être lié à plusieurs élèves."""

    __tablename__ = "guardian"
    __table_args__ = (UniqueConstraint("school_id", "phone", name="uq_guardian_school_phone"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    is_whatsapp: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)


class StudentGuardian(Base, TimestampMixin, SchoolScopedMixin):
    """Lien entre un élève et un parent, avec relation et priorité."""

    __tablename__ = "student_guardian"
    __table_args__ = (
        UniqueConstraint("student_id", "guardian_id", name="uq_student_guardian_pair"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("student.id", ondelete="CASCADE"), nullable=False, index=True
    )
    guardian_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("guardian.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    relationship: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
