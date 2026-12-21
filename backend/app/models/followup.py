"""Modèles de relances et de promesses de paiement (M5)."""

import uuid
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Enum, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.followup import PromiseStatus, ReminderChannel, ReminderStatus
from app.db.base import Base
from app.models.enums import enum_values
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class ReminderTemplate(Base, TimestampMixin, SchoolScopedMixin):
    """Modèle de message réutilisable ; l'archivage remplace la suppression."""

    __tablename__ = "reminder_template"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    body: Mapped[str] = mapped_column(String(2000), nullable=False)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReminderLog(Base, TimestampMixin, SchoolScopedMixin):
    """Relance préparée puis confirmée envoyée par un utilisateur (RG11)."""

    __tablename__ = "reminder_log"
    __table_args__ = (Index("ix_reminder_log_school_student", "school_id", "student_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    guardian_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("guardian.id", ondelete="RESTRICT"), nullable=True
    )
    guardian_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    channel: Mapped[ReminderChannel] = mapped_column(
        Enum(ReminderChannel, name="reminder_channel", values_callable=enum_values),
        nullable=False,
    )
    body: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[ReminderStatus] = mapped_column(
        Enum(ReminderStatus, name="reminder_status", values_callable=enum_values),
        nullable=False,
        default=ReminderStatus.PENDING,
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )


class PaymentPromise(Base, TimestampMixin, SchoolScopedMixin):
    """Promesse de paiement ; le caissier clôt explicitement son statut."""

    __tablename__ = "payment_promise"
    __table_args__ = (Index("ix_payment_promise_school_due", "school_id", "promised_date"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    promised_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[PromiseStatus] = mapped_column(
        Enum(PromiseStatus, name="promise_status", values_callable=enum_values),
        nullable=False,
        default=PromiseStatus.PENDING,
    )
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    closed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
