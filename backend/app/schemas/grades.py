"""Schémas notes, matières et présences (Lot 3)."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.grades import AttendanceStatus
from app.schemas.auth import StrictModel


class SubjectCreate(StrictModel):
    academic_year_id: UUID
    name: str = Field(min_length=1, max_length=120)
    coefficient: int = Field(default=1, ge=1, le=20)
    level_id: UUID | None = None
    classroom_id: UUID | None = None

    @model_validator(mode="after")
    def check_scope(self) -> "SubjectCreate":
        if (self.level_id is None) == (self.classroom_id is None):
            raise ValueError("Indiquez soit un niveau, soit une classe (pas les deux).")
        return self


class SubjectUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    coefficient: int | None = Field(default=None, ge=1, le=20)


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    level_id: UUID | None
    classroom_id: UUID | None
    name: str
    coefficient: int


class GradeUpsert(StrictModel):
    term_id: UUID
    student_id: UUID
    subject_id: UUID
    value: Decimal = Field(ge=0, le=20)
    appreciation: str | None = Field(default=None, max_length=300)


class GradeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    term_id: UUID
    student_id: UUID
    subject_id: UUID
    value: Decimal
    appreciation: str | None
    recorded_by: UUID


class GradeLineOut(BaseModel):
    subject_id: UUID
    subject_name: str
    coefficient: int
    value: Decimal | None = None
    appreciation: str | None = None


class ReportCardOut(BaseModel):
    student_id: UUID
    student_name: str
    matricule: str
    classroom_name: str
    term_label: str
    lines: list[GradeLineOut]
    average: Decimal | None = None
    rank: int | None = None
    class_size: int
    general_appreciation: str | None = None


class AttendanceCreate(StrictModel):
    academic_year_id: UUID
    classroom_id: UUID
    student_id: UUID
    date: date
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    classroom_id: UUID
    student_id: UUID
    date: date
    status: AttendanceStatus
    note: str | None
    recorded_by: UUID
