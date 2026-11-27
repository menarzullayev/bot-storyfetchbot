"""add_user_telegram_profile

Revision ID: 0013
Revises: 0012
Create Date: 2026-06-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("language_code", sa.String(length=16), nullable=True))
    op.add_column("users", sa.Column("is_premium", sa.Boolean(), nullable=True))
    op.add_column(
        "users",
        sa.Column("is_bot", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column("users", sa.Column("added_to_attachment_menu", sa.Boolean(), nullable=True))
    op.add_column("users", sa.Column("last_start_payload", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("first_start_payload", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "last_seen_at")
    op.drop_column("users", "first_start_payload")
    op.drop_column("users", "last_start_payload")
    op.drop_column("users", "added_to_attachment_menu")
    op.drop_column("users", "is_bot")
    op.drop_column("users", "is_premium")
    op.drop_column("users", "language_code")
