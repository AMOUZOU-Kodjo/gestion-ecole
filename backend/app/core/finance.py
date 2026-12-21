"""Énumérations du cœur financier (jalon M4)."""

from enum import StrEnum


class PaymentMethod(StrEnum):
    """Moyens de paiement acceptés (F5.1)."""

    CASH = "cash"
    MOBILE_MONEY = "mobile_money"
    BANK = "bank"
    CHEQUE = "cheque"


class PaymentStatus(StrEnum):
    """Statut d'un paiement : aucune suppression physique (RG6)."""

    VALID = "valid"
    CANCELLED = "cancelled"


class AllocationStatus(StrEnum):
    """Statut d'une imputation sur une échéance."""

    VALID = "valid"
    CANCELLED = "cancelled"


class CancellationStatus(StrEnum):
    """Cycle de vie d'une demande d'annulation (RG9)."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CashClosingStatus(StrEnum):
    """Statut d'une clôture de caisse journalière (F5.6)."""

    OPEN = "open"
    APPROVED = "approved"


class CashDirection(StrEnum):
    """Sens d'un mouvement de caisse hors scolarité."""

    IN = "in"
    OUT = "out"
