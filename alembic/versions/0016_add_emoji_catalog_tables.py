"""add_emoji_catalog_tables

Revision ID: 0016
Revises: 0015
Create Date: 2026-06-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "emoji_alt_ids",
        sa.Column("alt", sa.String(length=64), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("icon_custom_emoji_id", sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint("alt", "idx", name="pk_emoji_alt_ids_alt_idx"),
    )
    op.create_index("ix_emoji_alt_ids_alt", "emoji_alt_ids", ["alt"], unique=False)
    op.create_index("ix_emoji_alt_ids_idx", "emoji_alt_ids", ["idx"], unique=False)

    op.create_table(
        "emoji_alt_default_indexes",
        sa.Column("alt", sa.String(length=64), nullable=False),
        sa.Column("default_index", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("alt"),
    )
    op.create_index(
        "ix_emoji_alt_default_indexes_alt",
        "emoji_alt_default_indexes",
        ["alt"],
        unique=False,
    )

    op.create_table(
        "emoji_ui_key_alts",
        sa.Column("ui_key", sa.String(length=64), nullable=False),
        sa.Column("alt", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("ui_key", name="pk_emoji_ui_key_alts_ui_key"),
    )
    op.create_index("ix_emoji_ui_key_alts_alt", "emoji_ui_key_alts", ["alt"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_emoji_ui_key_alts_alt", table_name="emoji_ui_key_alts")
    op.drop_table("emoji_ui_key_alts")

    op.drop_index("ix_emoji_alt_default_indexes_alt", table_name="emoji_alt_default_indexes")
    op.drop_table("emoji_alt_default_indexes")

    op.drop_index("ix_emoji_alt_ids_idx", table_name="emoji_alt_ids")
    op.drop_index("ix_emoji_alt_ids_alt", table_name="emoji_alt_ids")
    op.drop_table("emoji_alt_ids")
