"""Schémas des paiements, reçus, annulations et clôtures (M4)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.finance import (
    CancellationStatus,
    CashClosingStatus,
    PaymentMethod,
    PaymentStatus,
)
from app.schemas.auth import StrictModel


class AllocationIn(StrictModel):
    """Imputation explicite sur une échéance."""

    student_fee_id: UUID
    amount: int = Field(gt=0)


class PaymentCreate(StrictModel):
    """Encaissement ; l'idempotence est portée par l'en-tête HTTP."""

    enrollment_id: UUID
    amount: int = Field(gt=0)
    method: PaymentMethod
    reference: str | None = Field(default=None, max_length=120)
    paid_at: datetime | None = None
    payer_name: str = Field(min_length=1, max_length=120)
    allow_advance: bool = False
    allocations: list[AllocationIn] | None = None

    @model_validator(mode="after")
    def verify_payment(self) -> "PaymentCreate":
        """Une référence mobile money est obligatoire ; les imputations doivent sommer au total."""
        if self.method is PaymentMethod.MOBILE_MONEY and not self.reference:
            raise ValueError("Une référence est obligatoire pour un paiement mobile money")
        if self.allocations is not None:
            identifiants = [imputation.student_fee_id for imputation in self.allocations]
            if len(set(identifiants)) != len(identifiants):
                raise ValueError("Une échéance ne peut apparaître qu'une fois")
            if sum(imputation.amount for imputation in self.allocations) != self.amount:
                raise ValueError("La somme des imputations doit égaler le montant du paiement")
        return self


class AllocationOut(BaseModel):
    """Imputation enregistrée."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_fee_id: UUID
    amount: int


class PaymentOut(BaseModel):
    """Paiement renvoyé par l'API, avec ses imputations."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID
    enrollment_id: UUID
    amount: int
    method: PaymentMethod
    reference: str | None
    paid_at: datetime
    payer_name: str
    received_by: UUID
    status: PaymentStatus
    unallocated_amount: int
    idempotency_key: str
    allocations: list[AllocationOut]
    receipt_number: str


class ReceiptOut(BaseModel):
    """Reçu avec sa signature de vérification publique."""

    id: UUID
    school_id: UUID
    payment_id: UUID
    number: str
    issued_at: datetime
    cancelled_at: datetime | None
    signature: str
    verify_url: str


class ReceiptVerificationOut(BaseModel):
    """Informations minimales renvoyées par la vérification publique."""

    number: str
    school_name: str
    student_name: str
    amount: int
    issued_at: datetime
    cancelled: bool


class CancellationCreate(StrictModel):
    """Motif obligatoire d'une demande d'annulation."""

    reason: str = Field(min_length=1, max_length=500)


class DecisionCreate(StrictModel):
    """Motif facultatif de la décision du directeur."""

    reason: str | None = Field(default=None, max_length=500)


class CancellationOut(BaseModel):
    """Demande d'annulation et son statut."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    payment_id: UUID
    requested_by: UUID
    reason: str
    status: CancellationStatus
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    decision_reason: str | None


class CashClosingCreate(StrictModel):
    """Montants comptés par moyen de paiement pour une date."""

    closing_date: date
    counted_cash: int = Field(ge=0)
    counted_mobile_money: int = Field(ge=0)
    counted_bank: int = Field(ge=0)
    counted_cheque: int = Field(ge=0)


class CashClosingOut(BaseModel):
    """Clôture avec écarts calculés par moyen de paiement."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    closing_date: date
    expected_amounts: dict[str, int]
    counted_amounts: dict[str, int]
    difference_amounts: dict[str, int]
    status: CashClosingStatus
    created_by: UUID
    approved_by: UUID | None
    approved_at: datetime | None
