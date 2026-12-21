"""Schémas caisse entrées/sorties (Lot 1)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.finance import CashDirection
from app.schemas.auth import StrictModel


class CashEntryCreate(StrictModel):
    direction: CashDirection
    amount: int = Field(gt=0)
    category: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=300)
    happened_at: datetime | None = None
    payment_id: UUID | None = None
    note: str | None = Field(default=None, max_length=500)


class CashEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    direction: CashDirection
    amount: int
    category: str
    reason: str
    happened_at: datetime
    recorded_by: UUID
    recorded_by_name: str | None = None
    payment_id: UUID | None = None
    note: str | None = None


class CashSummaryOut(BaseModel):
    total_in: int
    total_out: int
    balance: int
