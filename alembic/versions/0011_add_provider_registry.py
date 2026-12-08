"""add_provider_registry

Revision ID: 0011
Revises: 0010
Create Date: 2026-06-14
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "provider_registry",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("provider_name", sa.String(length=128), nullable=False),
        sa.Column("provider_version", sa.String(length=32), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.text("0"), nullable=False),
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
            "provider_name", "provider_version", name="uq_provider_registry_name_version"
        ),
    )
    op.create_index(
        "ix_provider_registry_provider_name", "provider_registry", ["provider_name"], unique=False
    )
    op.create_index("ix_provider_registry_enabled", "provider_registry", ["enabled"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_provider_registry_enabled", table_name="provider_registry")
    op.drop_index("ix_provider_registry_provider_name", table_name="provider_registry")
    op.drop_table("provider_registry")
