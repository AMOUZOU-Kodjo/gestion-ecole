"""grades subjects attendance (lot 3)

Revision ID: 0010_grades_attendance
Revises: 0009_cash_entries
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0010_grades_attendance"
down_revision: str | Sequence[str] | None = "0009_cash_entries"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    attendance_status = postgresql.ENUM(
        "absent", "late", "justified", name="attendance_status", create_type=False
    )
    attendance_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "subject",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("level_id", sa.Uuid(), nullable=True),
        sa.Column("classroom_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("coefficient", sa.Integer(), nullable=False),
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
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["classroom_id"], ["classroom.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["level_id"], ["level.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_subject_school_id", "subject", ["school_id"])
    op.create_index("ix_subject_academic_year_id", "subject", ["academic_year_id"])
    op.create_index("ix_subject_level_id", "subject", ["level_id"])
    op.create_index("ix_subject_classroom_id", "subject", ["classroom_id"])
    op.create_index(
        "uq_subject_level_scope",
        "subject",
        ["school_id", "academic_year_id", "name", "level_id"],
        unique=True,
        postgresql_where=sa.text("classroom_id IS NULL"),
    )
    op.create_index(
        "uq_subject_classroom_scope",
        "subject",
        ["school_id", "academic_year_id", "name", "classroom_id"],
        unique=True,
        postgresql_where=sa.text("level_id IS NULL"),
    )

    op.create_table(
        "grade",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("term_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("value", sa.Numeric(4, 2), nullable=False),
        sa.Column("appreciation", sa.String(length=300), nullable=True),
        sa.Column("recorded_by", sa.Uuid(), nullable=False),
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
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recorded_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["subject_id"], ["subject.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["term_id"], ["term.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "school_id",
            "student_id",
            "subject_id",
            "term_id",
            name="uq_grade_student_subject_term",
        ),
    )
    op.create_index("ix_grade_school_id", "grade", ["school_id"])
    op.create_index("ix_grade_academic_year_id", "grade", ["academic_year_id"])
    op.create_index("ix_grade_term_id", "grade", ["term_id"])
    op.create_index("ix_grade_student_id", "grade", ["student_id"])
    op.create_index("ix_grade_subject_id", "grade", ["subject_id"])

    op.create_table(
        "attendance",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), nullable=False),
        sa.Column("classroom_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("status", attendance_status, nullable=False),
        sa.Column("note", sa.String(length=300), nullable=True),
        sa.Column("recorded_by", sa.Uuid(), nullable=False),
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
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_year.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["classroom_id"], ["classroom.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recorded_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "student_id", "date", name="uq_attendance_student_date"),
    )
    op.create_index("ix_attendance_school_id", "attendance", ["school_id"])
    op.create_index("ix_attendance_academic_year_id", "attendance", ["academic_year_id"])
    op.create_index("ix_attendance_classroom_id", "attendance", ["classroom_id"])
    op.create_index("ix_attendance_student_id", "attendance", ["student_id"])
    op.create_index("ix_attendance_date", "attendance", ["date"])


def downgrade() -> None:
    op.drop_index("ix_attendance_date", table_name="attendance")
    op.drop_index("ix_attendance_student_id", table_name="attendance")
    op.drop_index("ix_attendance_classroom_id", table_name="attendance")
    op.drop_index("ix_attendance_academic_year_id", table_name="attendance")
    op.drop_index("ix_attendance_school_id", table_name="attendance")
    op.drop_table("attendance")
    op.drop_index("ix_grade_subject_id", table_name="grade")
    op.drop_index("ix_grade_student_id", table_name="grade")
    op.drop_index("ix_grade_term_id", table_name="grade")
    op.drop_index("ix_grade_academic_year_id", table_name="grade")
    op.drop_index("ix_grade_school_id", table_name="grade")
    op.drop_table("grade")
    op.drop_index("uq_subject_classroom_scope", table_name="subject")
    op.drop_index("uq_subject_level_scope", table_name="subject")
    op.drop_index("ix_subject_classroom_id", table_name="subject")
    op.drop_index("ix_subject_level_id", table_name="subject")
    op.drop_index("ix_subject_academic_year_id", table_name="subject")
    op.drop_index("ix_subject_school_id", table_name="subject")
    op.drop_table("subject")
    attendance_status = postgresql.ENUM("absent", "late", "justified", name="attendance_status")
    attendance_status.drop(op.get_bind(), checkfirst=True)
