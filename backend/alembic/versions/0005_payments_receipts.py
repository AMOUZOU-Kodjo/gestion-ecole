"""Paiements, imputations, reçus et clôtures de caisse (jalon M4).

Revision ID: 0005_payments_receipts
Revises: 0004_fees_schedules
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_payments_receipts"
down_revision: str | None = "0004_fees_schedules"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUMS = {
    "payment_method": postgresql.ENUM(
        "cash", "mobile_money", "bank", "cheque", name="payment_method", create_type=False
    ),
    "payment_status": postgresql.ENUM(
        "valid", "cancelled", name="payment_status", create_type=False
    ),
    "allocation_status": postgresql.ENUM(
        "valid", "cancelled", name="allocation_status", create_type=False
    ),
    "cancellation_status": postgresql.ENUM(
        "pending", "approved", "rejected", name="cancellation_status", create_type=False
    ),
    "cash_closing_status": postgresql.ENUM(
        "open", "approved", name="cash_closing_status", create_type=False
    ),
}

TABLES = (
    "cash_closing",
    "cancellation_request",
    "idempotency_key",
    "receipt",
    "receipt_counter",
    "payment_allocation",
    "payment",
)


def upgrade() -> None:
    """Créer les tables du jalon M4."""
    bind = op.get_bind()
    for enum in ENUMS.values():
        enum.create(bind, checkfirst=True)

    op.create_table(
        "payment",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("enrollment_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("method", ENUMS["payment_method"], nullable=False),
        sa.Column("reference", sa.String(120), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payer_name", sa.String(120), nullable=False),
        sa.Column("received_by", sa.Uuid(), nullable=False),
        sa.Column("status", ENUMS["payment_status"], nullable=False),
        sa.Column("unallocated_amount", sa.BigInteger(), nullable=False),
        sa.Column("idempotency_key", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["enrollment_id"], ["enrollment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["received_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "idempotency_key", name="uq_payment_idem_key"),
    )
    for name in ("school_id", "student_id", "enrollment_id", "paid_at"):
        op.create_index(f"ix_payment_{name}", "payment", [name])

    op.create_table(
        "payment_allocation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=False),
        sa.Column("student_fee_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("status", ENUMS["allocation_status"], nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["payment_id"], ["payment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_fee_id"], ["student_fee.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("payment_id", "student_fee_id", name="uq_allocation_payment_fee"),
    )
    for name in ("school_id", "payment_id", "student_fee_id"):
        op.create_index(f"ix_payment_allocation_{name}", "payment_allocation", [name])

    op.create_table(
        "receipt_counter",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("last_number", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "academic_year_id", name="uq_receipt_counter_school_year"),
    )
    op.create_index("ix_receipt_counter_school_id", "receipt_counter", ["school_id"])

    op.create_table(
        "receipt",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(30), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["payment_id"], ["payment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "number", name="uq_receipt_school_number"),
        sa.UniqueConstraint("payment_id"),
    )
    op.create_index("ix_receipt_school_id", "receipt", ["school_id"])

    op.create_table(
        "idempotency_key",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(120), nullable=False),
        sa.Column("response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "key", name="uq_idempotency_school_key"),
    )
    op.create_index("ix_idempotency_key_school_id", "idempotency_key", ["school_id"])

    op.create_table(
        "cancellation_request",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("status", ENUMS["cancellation_status"], nullable=False),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["payment_id"], ["payment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["requested_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    for name in ("school_id", "payment_id"):
        op.create_index(f"ix_cancellation_request_{name}", "cancellation_request", [name])

    op.create_table(
        "cash_closing",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("closing_date", sa.Date(), nullable=False),
        sa.Column("expected_amounts", postgresql.JSONB(), nullable=False),
        sa.Column("counted_amounts", postgresql.JSONB(), nullable=False),
        sa.Column("difference_amounts", postgresql.JSONB(), nullable=False),
        sa.Column("status", ENUMS["cash_closing_status"], nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("approved_by", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approved_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "closing_date", name="uq_cash_closing_date"),
    )
    op.create_index("ix_cash_closing_school_id", "cash_closing", ["school_id"])


def downgrade() -> None:
    """Supprimer les tables du jalon M4."""
    for table in TABLES:
        op.drop_table(table)
    for enum in reversed(ENUMS.values()):
        enum.drop(op.get_bind(), checkfirst=True)
