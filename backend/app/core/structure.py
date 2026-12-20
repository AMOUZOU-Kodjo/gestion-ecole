"""Rôles et statuts de la structure scolaire."""

from enum import StrEnum

from app.core.roles import Role

STRUCTURE_MANAGERS = (Role.DIRECTOR, Role.SECRETARY)


class StudentStatus(StrEnum):
    """Statuts d'un élève (F3.1)."""

    ENROLLED = "enrolled"
    TRANSFERRED = "transferred"
    DROPPED = "dropped"


class EnrollmentStatus(StrEnum):
    """Statuts d'une inscription pour une année scolaire."""

    ACTIVE = "active"
    TRANSFERRED = "transferred"
    DROPPED = "dropped"


class DiscountKind(StrEnum):
    """Formes de remise autorisées (D017)."""

    AMOUNT = "amount"
    PERCENT = "percent"


class StudentFeeStatus(StrEnum):
    """Statuts d'une échéance (M3 ; `amount_paid` dérivé en M4)."""

    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"
    CANCELLED = "cancelled"
