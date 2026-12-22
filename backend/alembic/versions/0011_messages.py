"""messages and message_config (lot 4)

Revision ID: 0011_messages
Revises: 0010_grades_attendance
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0011_messages"
down_revision: str | Sequence[str] | None = "0010_grades_attendance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    channel = postgresql.ENUM("sms", "whatsapp", name="message_channel", create_type=False)
    status = postgresql.ENUM(
        "pending", "sent", "failed", "not_configured", name="message_status", create_type=False
    )
    channel.create(op.get_bind(), checkfirst=True)
    status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "message_config",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("channel", channel, nullable=False),
        sa.Column("provider", sa.String(length=80), nullable=False),
        sa.Column("api_url", sa.String(length=500), nullable=True),
        sa.Column("api_key", sa.String(length=500), nullable=True),
        sa.Column("sender", sa.String(length=120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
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
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "channel", name="uq_message_config_school_channel"),
    )
    op.create_index("ix_message_config_school_id", "message_config", ["school_id"])

    op.create_table(
        "message",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=True),
        sa.Column("recipient_name", sa.String(length=200), nullable=True),
        sa.Column("recipient_phone", sa.String(length=30), nullable=False),
        sa.Column("channel", channel, nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", status, nullable=False),
        sa.Column("provider", sa.String(length=80), nullable=True),
        sa.Column("error", sa.String(length=500), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.ForeignKeyConstraint(["created_by"], ["user.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["school_id"], ["school.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id"], ["student.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_message_school_id", "message", ["school_id"])
    op.create_index("ix_message_student_id", "message", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_message_student_id", table_name="message")
    op.drop_index("ix_message_school_id", table_name="message")
    op.drop_table("message")
    op.drop_index("ix_message_config_school_id", table_name="message_config")
    op.drop_table("message_config")
    status = postgresql.ENUM("pending", "sent", "failed", "not_configured", name="message_status")
    channel = postgresql.ENUM("sms", "whatsapp", name="message_channel")
    status.drop(op.get_bind(), checkfirst=True)
    channel.drop(op.get_bind(), checkfirst=True)
