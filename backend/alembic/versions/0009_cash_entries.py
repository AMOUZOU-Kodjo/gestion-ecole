"""cash entries (lot 1)

Revision ID: 0009_cash_entries
Revises: 0008_school_trial
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0009_cash_entries"
down_revision: str | Sequence[str] | None = "0008_school_trial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    cash_direction = postgresql.ENUM("in", "out", name="cash_direction", create_type=False)
    cash_direction.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "cash_entry",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("direction", cash_direction, nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("happened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_by", sa.Uuid(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["payment_id"], ["payment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recorded_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cash_entry_happened_at", "cash_entry", ["happened_at"], unique=False)
    op.create_index("ix_cash_entry_payment_id", "cash_entry", ["payment_id"], unique=False)
    op.create_index("ix_cash_entry_school_id", "cash_entry", ["school_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_cash_entry_school_id", table_name="cash_entry")
    op.drop_index("ix_cash_entry_payment_id", table_name="cash_entry")
    op.drop_index("ix_cash_entry_happened_at", table_name="cash_entry")
    op.drop_table("cash_entry")
    cash_direction = postgresql.ENUM("in", "out", name="cash_direction")
    cash_direction.drop(op.get_bind(), checkfirst=True)
