"""Frais, barèmes, remises et échéances (jalon M3).

Revision ID: 0004_fees_schedules
Revises: 0003_structure_students
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0004_fees_schedules"
down_revision: str | None = "0003_structure_students"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

discount_kind = postgresql.ENUM(
    "amount", "percent", name="discount_kind", create_type=False
)
student_fee_status = postgresql.ENUM(
    "unpaid", "partial", "paid", "cancelled", name="student_fee_status", create_type=False
)

TABLES = (
    "student_fee",
    "discount",
    "fee_schedule_line",
    "fee_schedule",
    "fee_type",
)


def upgrade() -> None:
    """Créer les tables du jalon M3."""
    bind = op.get_bind()
    discount_kind.create(bind, checkfirst=True)
    student_fee_status.create(bind, checkfirst=True)

    op.create_table(
        "fee_type",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "code", name="uq_fee_type_school_code"),
    )
    op.create_index("ix_fee_type_school_id", "fee_type", ["school_id"])

    op.create_table(
        "fee_schedule",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("level_id", sa.Uuid(), nullable=False),
        sa.Column("fee_type_id", sa.Uuid(), nullable=False),
        sa.Column("total_amount", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["fee_type_id"], ["fee_type.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["level_id"], ["level.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "school_id",
            "academic_year_id",
            "level_id",
            "fee_type_id",
            name="uq_fee_schedule_scope",
        ),
    )
    op.create_index("ix_fee_schedule_school_id", "fee_schedule", ["school_id"])

    op.create_table(
        "fee_schedule_line",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("fee_schedule_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["fee_schedule_id"], ["fee_schedule.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fee_schedule_id", "rank", name="uq_fee_schedule_line_rank"),
    )
    op.create_index("ix_fee_schedule_line_school_id", "fee_schedule_line", ["school_id"])
    op.create_index(
        "ix_fee_schedule_line_fee_schedule_id", "fee_schedule_line", ["fee_schedule_id"]
    )

    op.create_table(
        "discount",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("enrollment_id", sa.Uuid(), nullable=False),
        sa.Column("kind", discount_kind, nullable=False),
        sa.Column("value", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("approved_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approved_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["enrollment_id"], ["enrollment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("enrollment_id", name="uq_discount_enrollment"),
    )
    op.create_index("ix_discount_school_id", "discount", ["school_id"])

    op.create_table(
        "student_fee",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("enrollment_id", sa.Uuid(), nullable=False),
        sa.Column("fee_type_id", sa.Uuid(), nullable=False),
        sa.Column("fee_schedule_line_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("amount_due", sa.BigInteger(), nullable=False),
        sa.Column("discount_amount", sa.BigInteger(), nullable=False),
        sa.Column("amount_paid", sa.BigInteger(), nullable=False),
        sa.Column("status", student_fee_status, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["enrollment_id"], ["enrollment.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["fee_schedule_line_id"], ["fee_schedule_line.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["fee_type_id"], ["fee_type.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "enrollment_id", "fee_schedule_line_id", name="uq_student_fee_enrollment_line"
        ),
    )
    op.create_index("ix_student_fee_school_id", "student_fee", ["school_id"])
    op.create_index("ix_student_fee_enrollment_id", "student_fee", ["enrollment_id"])


def downgrade() -> None:
    """Supprimer les tables du jalon M3."""
    for table in TABLES:
        op.drop_table(table)
    student_fee_status.drop(op.get_bind(), checkfirst=True)
    discount_kind.drop(op.get_bind(), checkfirst=True)
