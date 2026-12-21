"""Paiements, imputations, reçus, annulations et clôtures de caisse (M4)."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.finance import (
    AllocationStatus,
    CancellationStatus,
    CashClosingStatus,
    PaymentMethod,
    PaymentStatus,
)
from app.db.base import Base
from app.models.enums import enum_values
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class Payment(Base, TimestampMixin, SchoolScopedMixin):
    """Encaissement immuable ; l'annulation se fait par statut."""

    __tablename__ = "payment"
    __table_args__ = (
        UniqueConstraint("school_id", "idempotency_key", name="uq_payment_idem_key"),
        Index("ix_payment_school_paid_at", "school_id", "paid_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("enrollment.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod, name="payment_method", values_callable=enum_values), nullable=False
    )
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    payer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    received_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus, name="payment_status", values_callable=enum_values),
        nullable=False,
        default=PaymentStatus.VALID,
    )
    unallocated_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)


class PaymentAllocation(Base, TimestampMixin, SchoolScopedMixin):
    """Part d'un paiement imputée à une échéance."""

    __tablename__ = "payment_allocation"
    __table_args__ = (
        UniqueConstraint("payment_id", "student_fee_id", name="uq_allocation_payment_fee"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    student_fee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student_fee.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[AllocationStatus] = mapped_column(
        Enum(AllocationStatus, name="allocation_status", values_callable=enum_values),
        nullable=False,
        default=AllocationStatus.VALID,
    )


class ReceiptCounter(Base, TimestampMixin, SchoolScopedMixin):
    """Compteur verrouillé : une seule ligne par école et par année scolaire."""

    __tablename__ = "receipt_counter"
    __table_args__ = (
        UniqueConstraint("school_id", "academic_year_id", name="uq_receipt_counter_school_year"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
    )
    last_number: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)


class Receipt(Base, TimestampMixin, SchoolScopedMixin):
    """Reçu immuable ; seule la date d'annulation peut être renseignée."""

    __tablename__ = "receipt"
    __table_args__ = (UniqueConstraint("school_id", "number", name="uq_receipt_school_number"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
    )
    number: Mapped[str] = mapped_column(String(30), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IdempotencyKey(Base, TimestampMixin, SchoolScopedMixin):
    """Réponse mémorisée d'une requête de paiement répétée."""

    __tablename__ = "idempotency_key"
    __table_args__ = (UniqueConstraint("school_id", "key", name="uq_idempotency_school_key"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    response: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)


class CancellationRequest(Base, TimestampMixin, SchoolScopedMixin):
    """Demande d'annulation : le caissier demande, le directeur décide."""

    __tablename__ = "cancellation_request"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    requested_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[CancellationStatus] = mapped_column(
        Enum(CancellationStatus, name="cancellation_status", values_callable=enum_values),
        nullable=False,
        default=CancellationStatus.PENDING,
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)


class CashClosing(Base, TimestampMixin, SchoolScopedMixin):
    """Clôture journalière : totaux attendus, comptés et écarts par moyen."""

    __tablename__ = "cash_closing"
    __table_args__ = (UniqueConstraint("school_id", "closing_date", name="uq_cash_closing_date"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    closing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_amounts: Mapped[dict[str, int]] = mapped_column(JSONB, nullable=False)
    counted_amounts: Mapped[dict[str, int]] = mapped_column(JSONB, nullable=False)
    difference_amounts: Mapped[dict[str, int]] = mapped_column(JSONB, nullable=False)
    status: Mapped[CashClosingStatus] = mapped_column(
        Enum(CashClosingStatus, name="cash_closing_status", values_callable=enum_values),
        nullable=False,
        default=CashClosingStatus.OPEN,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
