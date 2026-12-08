"""add_payments

Revision ID: 0007
Revises: 0006
Create Date: 2026-06-14
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROVIDER = sa.Enum(
    "telegram_stars",
    "p2p",
    "click",
    "payme",
    "crypto",
    "manual",
    name="paymentprovider",
    native_enum=False,
)
_STATUS = sa.Enum(
    "pending",
    "verified",
    "completed",
    "failed",
    "cancelled",
    "expired",
    name="paymentstatus",
    native_enum=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    _PROVIDER.create(bind, checkfirst=True)
    _STATUS.create(bind, checkfirst=True)

    op.create_table(
        "payments",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), nullable=False),
        sa.Column("provider", _PROVIDER, nullable=False),
        sa.Column("amount", sa.Numeric(18, 4), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column("status", _STATUS, server_default="pending", nullable=False),
        sa.Column("external_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "metadata",
            sa.JSON(),
            nullable=False,
            **({} if op.get_bind().dialect.name == "mysql" else {"server_default": "{}"}),
        ),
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
            ["user_id"], ["users.id"], name="fk_payments_user_id", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_payments_user_id", "payments", ["user_id"], unique=False)
    op.create_index("ix_payments_status", "payments", ["status"], unique=False)
    op.create_index("ix_payments_provider", "payments", ["provider"], unique=False)
    op.create_index(
        "ix_payments_external_reference", "payments", ["external_reference"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_payments_external_reference", table_name="payments")
    op.drop_index("ix_payments_provider", table_name="payments")
    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_index("ix_payments_user_id", table_name="payments")
    op.drop_table("payments")
    bind = op.get_bind()
    _STATUS.drop(bind, checkfirst=True)
    _PROVIDER.drop(bind, checkfirst=True)
