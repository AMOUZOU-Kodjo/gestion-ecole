"""Index composites du jalon M7 (filtres multi-écoles).

Revision ID: 0007_m7_indexes
Revises: 0006_followup_dashboard
Create Date: 2026-12-21
"""

from alembic import op

revision: str = "0007_m7_indexes"
down_revision: str | None = "0006_followup_dashboard"
branch_labels: str | None = None
depends_on: str | None = None

INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ix_student_school_name", "student", ("school_id", "last_name", "first_name")),
    ("ix_enrollment_school_student", "enrollment", ("school_id", "student_id")),
    ("ix_student_fee_school_due_date", "student_fee", ("school_id", "due_date")),
    ("ix_student_fee_school_status", "student_fee", ("school_id", "status")),
    ("ix_payment_school_paid_at", "payment", ("school_id", "paid_at")),
    ("ix_reminder_log_school_student", "reminder_log", ("school_id", "student_id")),
    ("ix_payment_promise_school_due", "payment_promise", ("school_id", "promised_date")),
)


def upgrade() -> None:
    """Créer les index composites utilisés par les listes filtrées."""
    for name, table, columns in INDEXES:
        op.create_index(name, table, list(columns))


def downgrade() -> None:
    """Retirer les index composites."""
    for name, table, _columns in reversed(INDEXES):
        op.drop_index(name, table_name=table)
