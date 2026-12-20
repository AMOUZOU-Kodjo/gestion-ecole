"""Énumérations des impayés, relances, promesses et tableaux de bord (M5)."""

from enum import StrEnum


class ReminderStatus(StrEnum):
    """File de suivi d'une relance : préparée puis confirmée envoyée (F6.5)."""

    PENDING = "pending"
    SENT = "sent"


class ReminderChannel(StrEnum):
    """Canaux préparés en phase 1 ; aucun envoi automatique (F6.4)."""

    WHATSAPP = "whatsapp"
    SMS = "sms"


class PromiseStatus(StrEnum):
    """Cycle manuel d'une promesse de paiement (décision M5)."""

    PENDING = "pending"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class DashboardPeriod(StrEnum):
    """Périodes calendaires du tableau de bord (décision M5)."""

    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class ExportFormat(StrEnum):
    """Formats disponibles pour les exports (F7.2, décision M5)."""

    CSV = "csv"
    XLSX = "xlsx"
    PDF = "pdf"
