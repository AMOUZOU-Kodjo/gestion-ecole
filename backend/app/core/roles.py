"""Rôles de la plateforme (D006 ; rôle élève ajouté en D051)."""

from enum import StrEnum


class Role(StrEnum):
    """Rôles possibles d'un utilisateur."""

    SUPER_ADMIN = "super_admin"
    DIRECTOR = "director"
    ACCOUNTANT = "accountant"
    SECRETARY = "secretary"
    TEACHER = "teacher"
    PARENT = "parent"
    STUDENT = "student"


SCHOOL_ROLES = tuple(role for role in Role if role is not Role.SUPER_ADMIN)
ROLE_VALUES = {role.value for role in Role}
