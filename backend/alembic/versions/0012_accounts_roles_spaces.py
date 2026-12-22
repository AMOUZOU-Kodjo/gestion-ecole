"""Comptes eleve/parent lies et fondations espaces.

Revision ID: 0012_accounts_roles_spaces
Revises: 0011_messages
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012_accounts_roles_spaces"
down_revision: str | None = "0011_messages"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ALTER TYPE ADD VALUE cannot run inside a transaction on PostgreSQL.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'student'")

    op.add_column("user", sa.Column("student_id", sa.Uuid(), nullable=True))
    op.add_column("user", sa.Column("guardian_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_user_student_id_student",
        "user",
        "student",
        ["student_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_user_guardian_id_guardian",
        "user",
        "guardian",
        ["guardian_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_user_student_id", "user", ["student_id"], unique=True)
    op.create_index("ix_user_guardian_id", "user", ["guardian_id"], unique=True)

    op.create_table(
        "teacher_profile",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("education_level", sa.String(length=120), nullable=True),
        sa.Column("diplomas", sa.String(length=1000), nullable=True),
        sa.Column("notes", sa.String(length=2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "user_id", name="uq_teacher_profile_school_user"),
    )
    op.create_index("ix_teacher_profile_school_id", "teacher_profile", ["school_id"])
    op.create_index("ix_teacher_profile_user_id", "teacher_profile", ["user_id"], unique=True)

    op.create_table(
        "teacher_payment",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("kind", sa.String(length=30), nullable=False),
        sa.Column("method", sa.String(length=40), nullable=True),
        sa.Column("reference", sa.String(length=120), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_teacher_payment_school_id", "teacher_payment", ["school_id"])
    op.create_index("ix_teacher_payment_user_id", "teacher_payment", ["user_id"])

    op.create_table(
        "timetable_entry",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("classroom_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=True),
        sa.Column("teacher_user_id", sa.Uuid(), nullable=True),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.String(length=5), nullable=False),
        sa.Column("end_time", sa.String(length=5), nullable=False),
        sa.Column("room", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["classroom_id"], ["classroom.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["subject_id"], ["subject.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["teacher_user_id"], ["user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_timetable_entry_school_id", "timetable_entry", ["school_id"])
    op.create_index("ix_timetable_entry_classroom_id", "timetable_entry", ["classroom_id"])
    op.create_index("ix_timetable_entry_teacher_user_id", "timetable_entry", ["teacher_user_id"])


def downgrade() -> None:
    op.drop_index("ix_timetable_entry_teacher_user_id", table_name="timetable_entry")
    op.drop_index("ix_timetable_entry_classroom_id", table_name="timetable_entry")
    op.drop_index("ix_timetable_entry_school_id", table_name="timetable_entry")
    op.drop_table("timetable_entry")
    op.drop_index("ix_teacher_payment_user_id", table_name="teacher_payment")
    op.drop_index("ix_teacher_payment_school_id", table_name="teacher_payment")
    op.drop_table("teacher_payment")
    op.drop_index("ix_teacher_profile_user_id", table_name="teacher_profile")
    op.drop_index("ix_teacher_profile_school_id", table_name="teacher_profile")
    op.drop_table("teacher_profile")
    op.drop_index("ix_user_guardian_id", table_name="user")
    op.drop_index("ix_user_student_id", table_name="user")
    op.drop_constraint("fk_user_guardian_id_guardian", "user", type_="foreignkey")
    op.drop_constraint("fk_user_student_id_student", "user", type_="foreignkey")
    op.drop_column("user", "guardian_id")
    op.drop_column("user", "student_id")
    # PostgreSQL cannot remove enum values safely; left in place.
