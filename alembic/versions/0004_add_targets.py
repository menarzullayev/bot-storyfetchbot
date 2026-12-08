"""add_targets

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-14
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ENTITY_TYPE = sa.Enum(
    "telegram_user",
    "telegram_channel",
    "telegram_chat",
    name="targetentitytype",
    native_enum=False,
)
_STATUS = sa.Enum("active", "disabled", "deleted", name="targetstatus", native_enum=False)


def upgrade() -> None:
    bind = op.get_bind()
    _ENTITY_TYPE.create(bind, checkfirst=True)
    _STATUS.create(bind, checkfirst=True)

    op.create_table(
        "targets",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("entity_type", _ENTITY_TYPE, server_default="telegram_user", nullable=False),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column(
            "last_story_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), nullable=True
        ),
        sa.Column("last_story_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", _STATUS, server_default="active", nullable=False),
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
        sa.UniqueConstraint(
            "entity_type",
            "telegram_user_id",
            name="uq_targets_entity_type_telegram_user_id",
        ),
    )
    op.create_index("ix_targets_entity_type", "targets", ["entity_type"], unique=False)
    op.create_index("ix_targets_status", "targets", ["status"], unique=False)
    op.create_index("ix_targets_last_check_at", "targets", ["last_check_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_targets_last_check_at", table_name="targets")
    op.drop_index("ix_targets_status", table_name="targets")
    op.drop_index("ix_targets_entity_type", table_name="targets")
    op.drop_table("targets")
    bind = op.get_bind()
    _STATUS.drop(bind, checkfirst=True)
    _ENTITY_TYPE.drop(bind, checkfirst=True)
