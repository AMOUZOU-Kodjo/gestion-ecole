"""Schémas de l'école."""

from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict, Field

from app.schemas.auth import StrictModel


class SchoolBase(StrictModel):
    """Champs configurables du profil d'école."""

    name: str = Field(min_length=1, max_length=200)
    logo_url: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=30)
    receipt_header: str | None = Field(default=None, max_length=1000)


class SchoolCreate(SchoolBase):
    """Création par le super-administrateur."""


class SchoolUpdate(StrictModel):
    """Modification partielle du profil."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    logo_url: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=30)
    receipt_header: str | None = Field(default=None, max_length=1000)


class SchoolOut(SchoolBase):
    """École renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    created_at: datetime
    updated_at: datetime
