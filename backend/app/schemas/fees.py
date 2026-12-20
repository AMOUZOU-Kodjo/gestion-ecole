"""Schémas des frais, barèmes, remises et échéances."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.structure import DiscountKind, StudentFeeStatus
from app.schemas.auth import StrictModel


class FeeTypeCreate(StrictModel):
    """Création d'un type de frais."""

    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=30)


class FeeTypeOut(BaseModel):
    """Type de frais renvoyé par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    name: str
    code: str


class FeeScheduleLineCreate(StrictModel):
    """Une tranche du barème."""

    rank: int = Field(ge=0)
    due_date: date
    amount: int = Field(ge=0)


class FeeScheduleLineOut(BaseModel):
    """Tranche renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    fee_schedule_id: UUID
    rank: int
    due_date: date
    amount: int


class FeeScheduleCreate(StrictModel):
    """Barème complet : le total doit être la somme de ses tranches (D017)."""

    academic_year_id: UUID
    level_id: UUID
    fee_type_id: UUID
    total_amount: int = Field(ge=0)
    lines: list[FeeScheduleLineCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def verify_total(self) -> "FeeScheduleCreate":
        """Éviter un barème dont le total contredit ses échéances."""
        if sum(line.amount for line in self.lines) != self.total_amount:
            raise ValueError("Le total doit être la somme des montants des tranches")
        if len({line.rank for line in self.lines}) != len(self.lines):
            raise ValueError("Les rangs de tranches doivent être uniques")
        return self


class FeeScheduleOut(BaseModel):
    """Barème et ses tranches."""

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    level_id: UUID
    fee_type_id: UUID
    total_amount: int
    lines: list[FeeScheduleLineOut]


class DiscountCreate(StrictModel):
    """Remise sur une inscription ; le motif est obligatoire (F4.4)."""

    kind: DiscountKind
    value: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def verify_percent(self) -> "DiscountCreate":
        """Un pourcentage ne peut pas dépasser 100."""
        if self.kind is DiscountKind.PERCENT and self.value > 100:
            raise ValueError("Un pourcentage ne peut pas dépasser 100")
        return self


class DiscountOut(BaseModel):
    """Remise enregistrée."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    enrollment_id: UUID
    kind: DiscountKind
    value: int
    reason: str
    approved_by: UUID
    created_at: datetime


class StudentFeeOut(BaseModel):
    """Échéance d'un élève."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    enrollment_id: UUID
    fee_type_id: UUID
    fee_schedule_line_id: UUID
    label: str
    due_date: date
    amount_due: int
    discount_amount: int
    amount_paid: int
    status: StudentFeeStatus


class FeeGenerationReport(BaseModel):
    """Résultat d'une génération idempotente."""

    created: int
    total: int
    fees: list[StudentFeeOut]
