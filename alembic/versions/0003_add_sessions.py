"""add_sessions

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-14
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OWNER_TYPE = sa.Enum("user", "shared", "system", name="sessionownertype", native_enum=False)
_RISK_TIER = sa.Enum("trusted", "normal", "quarantine", name="sessionrisktier", native_enum=False)
_STATUS = sa.Enum(
    "active",
    "cooldown",
    "disabled",
    "deleted",
    "invalid",
    name="sessionstatus",
    native_enum=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    _OWNER_TYPE.create(bind, checkfirst=True)
    _RISK_TIER.create(bind, checkfirst=True)
    _STATUS.create(bind, checkfirst=True)

    op.create_table(
        "sessions",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("owner_type", _OWNER_TYPE, nullable=False),
        sa.Column("owner_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), nullable=True),
        sa.Column("encrypted_session", sa.Text(), nullable=False),
        sa.Column("risk_tier", _RISK_TIER, server_default="normal", nullable=False),
        # MySQL rejects a server default on JSON (error 1101): the ORM default fills it there.
        sa.Column(
            "capabilities",
            sa.JSON(),
            nullable=False,
            **({} if op.get_bind().dialect.name == "mysql" else {"server_default": "[]"}),
        ),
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
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name="fk_sessions_owner_user", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sessions_status", "sessions", ["status"], unique=False)
    op.create_index("ix_sessions_owner_type", "sessions", ["owner_type"], unique=False)
    op.create_index("ix_sessions_risk_tier", "sessions", ["risk_tier"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_sessions_risk_tier", table_name="sessions")
    op.drop_index("ix_sessions_owner_type", table_name="sessions")
    op.drop_index("ix_sessions_status", table_name="sessions")
    op.drop_table("sessions")
    bind = op.get_bind()
    _STATUS.drop(bind, checkfirst=True)
    _RISK_TIER.drop(bind, checkfirst=True)
    _OWNER_TYPE.drop(bind, checkfirst=True)
