"""Schémas des utilisateurs."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.roles import Role
from app.schemas.auth import StrictModel


class UserCreate(StrictModel):
    """Création d'un utilisateur dans l'école du jeton."""

    full_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=200)
    role: Role

    @model_validator(mode="after")
    def verify_identifier(self) -> "UserCreate":
        """Un compte doit avoir au moins un identifiant de connexion."""
        if not self.email and not self.phone:
            raise ValueError("Un e-mail ou un téléphone est requis")
        return self


class UserUpdate(StrictModel):
    """Modification partielle (le rôle est limité par la route)."""

    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=200)


class UserOut(BaseModel):
    """Utilisateur renvoyé par l'API (jamais le mot de passe)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID | None
    full_name: str
    email: str | None
    phone: str | None
    role: Role
    is_active: bool
    created_at: datetime
