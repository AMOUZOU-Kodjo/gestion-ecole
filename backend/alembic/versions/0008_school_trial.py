"""Ajout de la période d'essai sur les écoles.

Revision ID: 0008_school_trial
Revises: 0007_m7_indexes
Create Date: 2026-12-21
"""

import sqlalchemy as sa

from alembic import op

revision: str = "0008_school_trial"
down_revision: str | None = "0007_m7_indexes"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Ajouter la date de fin d'essai (nullable = pas d'essai)."""
    op.add_column("school", sa.Column("trial_ends_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Retirer la date de fin d'essai."""
    op.drop_column("school", "trial_ends_at")
