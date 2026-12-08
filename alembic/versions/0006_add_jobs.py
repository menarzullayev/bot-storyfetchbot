"""add_jobs

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-14
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_QUEUE = sa.Enum(
    "media_free",
    "media_premium",
    "watch_check",
    "watch_notify",
    "admin_tasks",
    "maintenance",
    name="jobqueue",
    native_enum=False,
)
_STATUS = sa.Enum(
    "pending",
    "running",
    "completed",
    "failed",
    "cancelled",
    "dead_letter",
    name="jobstatus",
    native_enum=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    _QUEUE.create(bind, checkfirst=True)
    _STATUS.create(bind, checkfirst=True)

    op.create_table(
        "jobs",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("queue", _QUEUE, nullable=False),
        sa.Column("type", sa.String(length=128), nullable=False),
        sa.Column(
            "payload",
            sa.JSON(),
            nullable=False,
            **({} if op.get_bind().dialect.name == "mysql" else {"server_default": "{}"}),
        ),
        sa.Column("status", _STATUS, server_default="pending", nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="3", nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_jobs_queue", "jobs", ["queue"], unique=False)
    op.create_index("ix_jobs_status", "jobs", ["status"], unique=False)
    op.create_index("ix_jobs_scheduled_at", "jobs", ["scheduled_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_jobs_scheduled_at", table_name="jobs")
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_index("ix_jobs_queue", table_name="jobs")
    op.drop_table("jobs")
    bind = op.get_bind()
    _STATUS.drop(bind, checkfirst=True)
    _QUEUE.drop(bind, checkfirst=True)
