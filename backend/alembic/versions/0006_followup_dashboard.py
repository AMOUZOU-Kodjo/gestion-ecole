"""Relances et promesses de paiement (jalon M5).

Revision ID: 0006_followup_dashboard
Revises: 0005_payments_receipts
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006_followup_dashboard"
down_revision: str | None = "0005_payments_receipts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUMS = {
    "reminder_channel": postgresql.ENUM(
        "whatsapp", "sms", name="reminder_channel", create_type=False
    ),
    "reminder_status": postgresql.ENUM(
        "pending", "sent", name="reminder_status", create_type=False
    ),
    "promise_status": postgresql.ENUM(
        "pending", "fulfilled", "cancelled", name="promise_status", create_type=False
    ),
}

TABLES = (
    "payment_promise",
    "reminder_log",
    "reminder_template",
)


def upgrade() -> None:
    """Créer les tables du jalon M5."""
    bind = op.get_bind()
    for enum in ENUMS.values():
        enum.create(bind, checkfirst=True)

    op.create_table(
        "reminder_template",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("body", sa.String(2000), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reminder_template_school_id", "reminder_template", ["school_id"])

    op.create_table(
        "reminder_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("guardian_id", sa.Uuid(), nullable=True),
        sa.Column("guardian_phone", sa.String(30), nullable=True),
        sa.Column("channel", ENUMS["reminder_channel"], nullable=False),
        sa.Column("body", sa.String(2000), nullable=False),
        sa.Column("status", ENUMS["reminder_status"], nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["guardian_id"], ["guardian.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["sent_by"], ["user.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    for name in ("school_id", "student_id"):
        op.create_index(f"ix_reminder_log_{name}", "reminder_log", [name])

    op.create_table(
        "payment_promise",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("promised_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("status", ENUMS["promise_status"], nullable=False),
        sa.Column("note", sa.String(500), nullable=True),
        sa.Column("closed_by", sa.Uuid(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["closed_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    for name in ("school_id", "student_id", "promised_date"):
        op.create_index(f"ix_payment_promise_{name}", "payment_promise", [name])


def downgrade() -> None:
    """Supprimer les tables du jalon M5."""
    for table in TABLES:
        op.drop_table(table)
    bind = op.get_bind()
    for enum in reversed(list(ENUMS.values())):
        enum.drop(bind, checkfirst=True)
