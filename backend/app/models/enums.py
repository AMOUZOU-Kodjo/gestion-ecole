"""Adaptateur d'enums : la base stocke les valeurs, pas les noms Python."""

from enum import StrEnum


def enum_values(enum: type[StrEnum]) -> list[str]:
    """Valeurs à écrire dans la colonne PostgreSQL (identiques aux migrations)."""
    return [membre.value for membre in enum]
