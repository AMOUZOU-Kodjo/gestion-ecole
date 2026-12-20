"""Schémas d'authentification."""

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    """Refuse tout champ inattendu (notamment un `school_id` forgé)."""

    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    """Connexion par e-mail ou téléphone."""

    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    """Jeton d'accès renvoyé au client."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class PasswordForgotRequest(StrictModel):
    """Demande de réinitialisation."""

    identifier: str = Field(min_length=1, max_length=255)


class PasswordResetRequest(StrictModel):
    """Nouveau mot de passe accompagné du jeton reçu par e-mail."""

    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=200)


class MessageResponse(BaseModel):
    """Réponse générique sans fuite d'information."""

    message: str
