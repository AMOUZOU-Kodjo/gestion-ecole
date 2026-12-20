"""Schémas de la structure scolaire."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.auth import StrictModel


class AcademicYearCreate(StrictModel):
    """Création d'une année scolaire."""

    label: str = Field(min_length=4, max_length=20)
    start_date: date
    end_date: date
    is_current: bool = False

    @model_validator(mode="after")
    def verify_period(self) -> "AcademicYearCreate":
        """Une année se termine après avoir commencé."""
        if self.end_date <= self.start_date:
            raise ValueError("La date de fin doit suivre la date de début")
        return self


class AcademicYearUpdate(StrictModel):
    """Modification partielle ; la fermeture a sa propre route."""

    label: str | None = Field(default=None, min_length=4, max_length=20)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None


class AcademicYearOut(BaseModel):
    """Année scolaire renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    label: str
    start_date: date
    end_date: date
    is_current: bool
    closed_at: datetime | None


class TermCreate(StrictModel):
    """Création d'une période."""

    academic_year_id: UUID
    name: str = Field(min_length=1, max_length=50)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def verify_period(self) -> "TermCreate":
        """Une période se termine après avoir commencé."""
        if self.end_date <= self.start_date:
            raise ValueError("La date de fin doit suivre la date de début")
        return self


class TermOut(BaseModel):
    """Période renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    name: str
    start_date: date
    end_date: date


class LevelCreate(StrictModel):
    """Création d'un niveau."""

    name: str = Field(min_length=1, max_length=80)
    position: int = Field(ge=0)


class LevelOut(BaseModel):
    """Niveau renvoyé par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    name: str
    position: int


class ClassroomCreate(StrictModel):
    """Création d'une classe."""

    academic_year_id: UUID
    level_id: UUID
    name: str = Field(min_length=1, max_length=80)
    capacity: int | None = Field(default=None, ge=1)


class ClassroomOut(BaseModel):
    """Classe renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    level_id: UUID
    name: str
    capacity: int | None
