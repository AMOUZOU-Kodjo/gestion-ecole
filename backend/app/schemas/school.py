"""Schémas de l'école."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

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


class DemoSignupRequest(StrictModel):
    """Inscription démo self-service (30 jours)."""

    school_name: str = Field(min_length=1, max_length=200)
    school_address: str | None = Field(default=None, max_length=500)
    school_phone: str | None = Field(default=None, max_length=30)
    director_name: str = Field(min_length=1, max_length=200)
    director_email: str = Field(min_length=5, max_length=255)
    director_phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=200)


class SchoolOut(SchoolBase):
    """École renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    trial_ends_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DemoAccountOut(BaseModel):
    """Compte démo créé (affiché une seule fois)."""

    model_config = ConfigDict(extra="forbid")

    role: str
    full_name: str
    identifier: str
    password: str


class DemoSignupResponse(BaseModel):
    """Résultat de l'inscription démo."""

    model_config = ConfigDict(extra="forbid")

    school: SchoolOut
    trial_ends_at: datetime
    director_identifier: str
    demo_accounts: list[DemoAccountOut]
