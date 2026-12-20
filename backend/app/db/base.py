"""Base déclarative commune à tous les modèles SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Classe mère des modèles métier (aucun modèle en M0)."""
