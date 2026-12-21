"""Élèves, inscriptions et compteur de matricules."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.structure import EnrollmentStatus, StudentStatus
from app.db.base import Base
from app.models.enums import enum_values
from app.models.mixins import SchoolScopedMixin, TimestampMixin


class MatriculeCounter(Base, TimestampMixin, SchoolScopedMixin):
    """Compteur verrouillé, jamais décrémenté."""

    __tablename__ = "matricule_counter"
    __table_args__ = (
        UniqueConstraint("school_id", "academic_year_id", name="uq_matricule_counter_school_year"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    next_value: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Student(Base, TimestampMixin, SchoolScopedMixin):
    """Élève ; la suppression est un archivage logique."""

    __tablename__ = "student"
    __table_args__ = (
        UniqueConstraint("school_id", "matricule", name="uq_student_school_matricule"),
        Index("ix_student_school_name", "school_id", "last_name", "first_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("academic_year.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    matricule: Mapped[str] = mapped_column(String(16), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    sex: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[StudentStatus] = mapped_column(
        Enum(StudentStatus, name="student_status", values_callable=enum_values),
        nullable=False,
        default=StudentStatus.ENROLLED,
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Enrollment(Base, TimestampMixin, SchoolScopedMixin):
    """Inscription d'un élève dans une classe pour une année scolaire."""

    __tablename__ = "enrollment"
    __table_args__ = (
        UniqueConstraint("student_id", "academic_year_id", name="uq_enrollment_student_year"),
        Index("ix_enrollment_school_student", "school_id", "student_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("student.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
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
    status: Mapped[EnrollmentStatus] = mapped_column(
        Enum(EnrollmentStatus, name="enrollment_status", values_callable=enum_values),
        nullable=False,
        default=EnrollmentStatus.ACTIVE,
    )
