"""Frais, barèmes, remises et échéances élèves (jalon M3)."""

import uuid
from datetime import date

from sqlalchemy import (
    BigInteger,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.structure import DiscountKind, StudentFeeStatus
from app.db.base import Base
from app.models.enums import enum_values
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class FeeType(Base, TimestampMixin, SchoolScopedMixin):
    """Type de frais (inscription, scolarité, examen, cantine, etc.)."""

    __tablename__ = "fee_type"
    __table_args__ = (UniqueConstraint("school_id", "code", name="uq_fee_type_school_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)


class FeeSchedule(Base, TimestampMixin, SchoolScopedMixin):
    """Barème d'un type de frais pour un niveau et une année."""

    __tablename__ = "fee_schedule"
    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "academic_year_id",
            "level_id",
            "fee_type_id",
            name="uq_fee_schedule_scope",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
    )
    level_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("level.id", ondelete="RESTRICT"), nullable=False
    )
    fee_type_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("fee_type.id", ondelete="RESTRICT"), nullable=False
    )
    total_amount: Mapped[int] = mapped_column(BigInteger, nullable=False)


class FeeScheduleLine(Base, TimestampMixin, SchoolScopedMixin):
    """Tranche d'un barème : rang, date d'échéance et montant."""

    __tablename__ = "fee_schedule_line"
    __table_args__ = (
        UniqueConstraint("fee_schedule_id", "rank", name="uq_fee_schedule_line_rank"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fee_schedule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fee_schedule.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)


class Discount(Base, TimestampMixin, SchoolScopedMixin):
    """Remise d'un montant ou d'un pourcentage sur une inscription."""

    __tablename__ = "discount"
    __table_args__ = (UniqueConstraint("enrollment_id", name="uq_discount_enrollment"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("enrollment.id", ondelete="RESTRICT"), nullable=False
    )
    kind: Mapped[DiscountKind] = mapped_column(
        Enum(DiscountKind, name="discount_kind", values_callable=enum_values), nullable=False
    )
    value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    approved_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )


class StudentFee(Base, TimestampMixin, SchoolScopedMixin):
    """Échéance générée pour un élève ; `amount_paid` dérivé en M4."""

    __tablename__ = "student_fee"
    __table_args__ = (
        UniqueConstraint(
            "enrollment_id", "fee_schedule_line_id", name="uq_student_fee_enrollment_line"
        ),
        Index("ix_student_fee_school_due_date", "school_id", "due_date"),
        Index("ix_student_fee_school_status", "school_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("enrollment.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    fee_type_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("fee_type.id", ondelete="RESTRICT"), nullable=False
    )
    fee_schedule_line_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fee_schedule_line.id", ondelete="RESTRICT"),
        nullable=False,
    )
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_due: Mapped[int] = mapped_column(BigInteger, nullable=False)
    discount_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    amount_paid: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    status: Mapped[StudentFeeStatus] = mapped_column(
        Enum(StudentFeeStatus, name="student_fee_status", values_callable=enum_values),
        nullable=False,
        default=StudentFeeStatus.UNPAID,
    )
