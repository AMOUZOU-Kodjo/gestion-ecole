"""Schémas des impayés, relances, promesses, situations et tableaux de bord (M5)."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.finance import PaymentMethod, PaymentStatus
from app.core.followup import DashboardPeriod, PromiseStatus, ReminderChannel, ReminderStatus
from app.core.structure import StudentFeeStatus
from app.schemas.auth import StrictModel

VARIABLES_AUTORISEES = frozenset({"nom_parent", "nom_eleve", "montant", "echeance", "ecole"})


def validate_body(body: str) -> str:
    """Vérifier que le modèle n'utilise que les variables documentées (F6.3)."""
    import string

    if not body.strip():
        raise ValueError("Le corps du message ne peut pas être vide")
    for _, field_name, _, _ in string.Formatter().parse(body):
        if field_name is not None and field_name not in VARIABLES_AUTORISEES:
            raise ValueError(f"Variable de message inconnue : {field_name}")
    return body


class ReminderTemplateCreate(StrictModel):
    """Création d'un modèle de message."""

    name: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def verify_body(self) -> "ReminderTemplateCreate":
        validate_body(self.body)
        return self


class ReminderTemplateUpdate(StrictModel):
    """Modification partielle d'un modèle de message."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    body: str | None = Field(default=None, min_length=1, max_length=2000)

    @model_validator(mode="after")
    def verify_body(self) -> "ReminderTemplateUpdate":
        if self.body is not None:
            validate_body(self.body)
        if self.name is None and self.body is None:
            raise ValueError("Au moins un champ à modifier est requis")
        return self


class ReminderTemplateOut(BaseModel):
    """Modèle de message renvoyé par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    name: str
    body: str
    archived_at: datetime | None


class OverdueOut(BaseModel):
    """Une échéance en retard (RG4)."""

    student_id: UUID
    matricule: str
    student_name: str
    enrollment_id: UUID
    classroom_id: UUID
    classroom_name: str
    level_id: UUID
    level_name: str
    fee_id: UUID
    fee_label: str
    due_date: date
    amount_due: int
    amount_paid: int
    balance: int
    days_late: int


class ReminderPrepareIn(StrictModel):
    """Préparation unitaire ou groupée des relances (F6.4, F6.5)."""

    student_ids: list[UUID] | None = None
    template_id: UUID | None = None
    body: str | None = Field(default=None, max_length=2000)
    channel: ReminderChannel = ReminderChannel.WHATSAPP
    academic_year_id: UUID | None = None
    classroom_id: UUID | None = None
    level_id: UUID | None = None
    min_days_late: int = Field(default=0, ge=0)
    min_amount: int | None = Field(default=None, ge=1)
    max_amount: int | None = Field(default=None, ge=1)
    limit: int = Field(default=200, ge=1, le=500)

    @model_validator(mode="after")
    def verify_selection(self) -> "ReminderPrepareIn":
        if self.body is not None:
            validate_body(self.body)
        if (
            self.min_amount is not None
            and self.max_amount is not None
            and self.min_amount > self.max_amount
        ):
            raise ValueError("min_amount ne peut pas dépasser max_amount")
        return self


class ReminderOut(BaseModel):
    """Relance préparée avec son texte et son lien WhatsApp éventuel."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID
    student_name: str
    guardian_id: UUID | None
    guardian_phone: str | None
    channel: ReminderChannel
    body: str
    whatsapp_url: str | None
    status: ReminderStatus
    created_at: datetime
    sent_at: datetime | None
    sent_by: UUID


class ReminderUpdate(StrictModel):
    """Correction d'un brouillon tant qu'il n'est pas marqué envoyé (RG11)."""

    body: str | None = Field(default=None, max_length=2000)
    channel: ReminderChannel | None = None

    @model_validator(mode="after")
    def verify_update(self) -> "ReminderUpdate":
        if self.body is not None:
            validate_body(self.body)
        if self.body is None and self.channel is None:
            raise ValueError("Au moins un champ à modifier est requis")
        return self


class PromiseCreate(StrictModel):
    """Promesse de paiement avec date et montant (F6.6)."""

    student_id: UUID
    promised_date: date
    amount: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=500)


class PromiseUpdate(StrictModel):
    """Modification d'une promesse encore pendante."""

    promised_date: date | None = None
    amount: int | None = Field(default=None, gt=0)
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def verify_update(self) -> "PromiseUpdate":
        if self.promised_date is None and self.amount is None and self.note is None:
            raise ValueError("Au moins un champ à modifier est requis")
        return self


class PromiseClose(StrictModel):
    """Clôture manuelle d'une promesse."""

    status: Literal["fulfilled", "cancelled"]
    note: str | None = Field(default=None, max_length=500)


class PromiseOut(BaseModel):
    """Promesse renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID
    student_name: str
    promised_date: date
    amount: int
    status: PromiseStatus
    note: str | None
    closed_by: UUID | None
    closed_at: datetime | None


class StatementFeeOut(BaseModel):
    """Échéance d'un élève dans sa situation."""

    id: UUID
    label: str
    due_date: date
    amount_due: int
    discount_amount: int
    amount_paid: int
    balance: int
    status: StudentFeeStatus


class StatementPaymentOut(BaseModel):
    """Encaissement d'un élève dans sa situation."""

    id: UUID
    receipt_number: str
    amount: int
    method: PaymentMethod
    paid_at: datetime
    payer_name: str
    status: PaymentStatus


class StatementReminderOut(BaseModel):
    """Historique des relances d'un élève."""

    id: UUID
    channel: ReminderChannel
    status: ReminderStatus
    body: str
    created_at: datetime
    sent_at: datetime | None


class StatementPromiseOut(BaseModel):
    """Promesses enregistrées pour un élève."""

    id: UUID
    promised_date: date
    amount: int
    status: PromiseStatus
    note: str | None


class StatementOut(BaseModel):
    """Situation complète d'un élève (F6.2)."""

    school_id: UUID
    student_id: UUID
    matricule: str
    student_name: str
    classroom_name: str | None
    academic_year_label: str | None
    total_due: int
    total_paid: int
    balance: int
    overdue_amount: int
    fees: list[StatementFeeOut]
    payments: list[StatementPaymentOut]
    reminders: list[StatementReminderOut]
    promises: list[StatementPromiseOut]


class RankedOverdueOut(BaseModel):
    """Plus gros impayé du tableau de bord."""

    student_id: UUID
    matricule: str
    student_name: str
    classroom_name: str | None
    amount: int


class RateRowOut(BaseModel):
    """Taux de recouvrement par classe ou par niveau."""

    entity_id: UUID
    name: str
    expected_amount: int
    collected_amount: int
    outstanding_amount: int
    recovery_rate: float


class DashboardSummaryOut(BaseModel):
    """Synthèse du directeur (F7.1)."""

    period: DashboardPeriod
    period_start: date
    period_end: date
    expected_amount: int
    collected_amount: int
    outstanding_amount: int
    recovery_rate: float
    collected_today: int
    collected_week: int
    collected_month: int
    students_count: int = 0
    teachers_count: int = 0
    parents_count: int = 0
    classrooms_count: int = 0
    largest_overdue: list[RankedOverdueOut]
    by_classroom: list[RateRowOut]
    by_level: list[RateRowOut]


class DashboardByClassroomOut(BaseModel):
    """Détail des encaissements d'une classe sur la période."""

    period: DashboardPeriod
    period_start: date
    period_end: date
    rows: list[RateRowOut]
