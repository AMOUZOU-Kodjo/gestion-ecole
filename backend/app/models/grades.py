"""Notes, matières et présences (Lot 3)."""

import uuid
from datetime import date
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Date,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import enum_values
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class AttendanceStatus(StrEnum):
    ABSENT = "absent"
    LATE = "late"
    JUSTIFIED = "justified"


class Subject(Base, TimestampMixin, SchoolScopedMixin):
    """Matière définie par niveau ou par classe."""

    __tablename__ = "subject"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    level_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("level.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    classroom_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("classroom.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    coefficient: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Grade(Base, TimestampMixin, SchoolScopedMixin):
    """Note d'un élève sur 20 pour une matière et une période."""

    __tablename__ = "grade"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "student_id", "subject_id", "term_id", name="uq_grade_student_subject_term"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    term_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("term.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("subject.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    value: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    appreciation: Mapped[str | None] = mapped_column(String(300), nullable=True)
    recorded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )


class Attendance(Base, TimestampMixin, SchoolScopedMixin):
    """Présence journalière d'un élève."""

    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("school_id", "student_id", "date", name="uq_attendance_student_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    classroom_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("classroom.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, name="attendance_status", values_callable=enum_values),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    recorded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("user.id", ondelete="RESTRICT"), nullable=False
    )
