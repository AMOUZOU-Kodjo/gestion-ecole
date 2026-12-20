"""Structure scolaire, élèves et parents.

Revision ID: 0003_structure_students
Revises: 0002_auth_multi_tenant
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_structure_students"
down_revision: str | None = "0002_auth_multi_tenant"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

student_status = postgresql.ENUM(
    "enrolled", "transferred", "dropped", name="student_status", create_type=False
)
enrollment_status = postgresql.ENUM(
    "active", "transferred", "dropped", name="enrollment_status", create_type=False
)


def upgrade() -> None:
    """Créer les tables du jalon M2."""
    bind = op.get_bind()
    student_status.create(bind, checkfirst=True)
    enrollment_status.create(bind, checkfirst=True)

    op.create_table(
        "academic_year",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(20), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "label", name="uq_academic_year_school_label"),
    )
    op.create_index("ix_academic_year_school_id", "academic_year", ["school_id"])

    op.create_table(
        "term",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("academic_year_id", "name", name="uq_term_year_name"),
    )
    op.create_index("ix_term_school_id", "term", ["school_id"])
    op.create_index("ix_term_academic_year_id", "term", ["academic_year_id"])

    op.create_table(
        "level",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "name", name="uq_level_school_name"),
        sa.UniqueConstraint("school_id", "position", name="uq_level_school_position"),
    )
    op.create_index("ix_level_school_id", "level", ["school_id"])

    op.create_table(
        "classroom",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("level_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["level_id"], ["level.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "academic_year_id", "level_id", "name", name="uq_classroom_year_level_name"
        ),
    )
    op.create_index("ix_classroom_school_id", "classroom", ["school_id"])
    op.create_index("ix_classroom_academic_year_id", "classroom", ["academic_year_id"])
    op.create_index("ix_classroom_level_id", "classroom", ["level_id"])

    op.create_table(
        "matricule_counter",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("next_value", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "school_id", "academic_year_id", name="uq_matricule_counter_school_year"
        ),
    )
    op.create_index("ix_matricule_counter_school_id", "matricule_counter", ["school_id"])
    op.create_index(
        "ix_matricule_counter_academic_year_id", "matricule_counter", ["academic_year_id"]
    )

    op.create_table(
        "student",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("matricule", sa.String(16), nullable=False),
        sa.Column("last_name", sa.String(120), nullable=False),
        sa.Column("first_name", sa.String(120), nullable=False),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("sex", sa.String(10), nullable=True),
        sa.Column("status", student_status, nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "matricule", name="uq_student_school_matricule"),
    )
    op.create_index("ix_student_school_id", "student", ["school_id"])
    op.create_index("ix_student_academic_year_id", "student", ["academic_year_id"])

    op.create_table(
        "enrollment",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("classroom_id", sa.Uuid(), nullable=False),
        sa.Column("status", enrollment_status, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["classroom_id"], ["classroom.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", "academic_year_id", name="uq_enrollment_student_year"),
    )
    op.create_index("ix_enrollment_school_id", "enrollment", ["school_id"])
    op.create_index("ix_enrollment_student_id", "enrollment", ["student_id"])
    op.create_index("ix_enrollment_academic_year_id", "enrollment", ["academic_year_id"])
    op.create_index("ix_enrollment_classroom_id", "enrollment", ["classroom_id"])

    op.create_table(
        "guardian",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("phone", sa.String(30), nullable=False),
        sa.Column("is_whatsapp", sa.Boolean(), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "phone", name="uq_guardian_school_phone"),
    )
    op.create_index("ix_guardian_school_id", "guardian", ["school_id"])
    op.create_index("ix_guardian_phone", "guardian", ["phone"])

    op.create_table(
        "student_guardian",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("guardian_id", sa.Uuid(), nullable=False),
        sa.Column("relationship", sa.String(50), nullable=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["guardian_id"], ["guardian.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", "guardian_id", name="uq_student_guardian_pair"),
    )
    op.create_index("ix_student_guardian_school_id", "student_guardian", ["school_id"])
    op.create_index("ix_student_guardian_student_id", "student_guardian", ["student_id"])
    op.create_index("ix_student_guardian_guardian_id", "student_guardian", ["guardian_id"])


def downgrade() -> None:
    """Supprimer les tables du jalon M2."""
    for index, table in (
        ("ix_student_guardian_guardian_id", "student_guardian"),
        ("ix_student_guardian_student_id", "student_guardian"),
        ("ix_student_guardian_school_id", "student_guardian"),
        ("ix_guardian_phone", "guardian"),
        ("ix_guardian_school_id", "guardian"),
        ("ix_enrollment_classroom_id", "enrollment"),
        ("ix_enrollment_academic_year_id", "enrollment"),
        ("ix_enrollment_student_id", "enrollment"),
        ("ix_enrollment_school_id", "enrollment"),
        ("ix_student_academic_year_id", "student"),
        ("ix_student_school_id", "student"),
        ("ix_matricule_counter_academic_year_id", "matricule_counter"),
        ("ix_matricule_counter_school_id", "matricule_counter"),
        ("ix_classroom_level_id", "classroom"),
        ("ix_classroom_academic_year_id", "classroom"),
        ("ix_classroom_school_id", "classroom"),
        ("ix_level_school_id", "level"),
        ("ix_term_academic_year_id", "term"),
        ("ix_term_school_id", "term"),
        ("ix_academic_year_school_id", "academic_year"),
    ):
        op.drop_index(index, table_name=table)
    for table in (
        "student_guardian",
        "guardian",
        "enrollment",
        "student",
        "matricule_counter",
        "classroom",
        "level",
        "term",
        "academic_year",
    ):
        op.drop_table(table)
    enrollment_status.drop(op.get_bind(), checkfirst=True)
    student_status.drop(op.get_bind(), checkfirst=True)
