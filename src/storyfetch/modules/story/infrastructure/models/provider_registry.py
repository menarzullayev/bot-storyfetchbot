"""Provider registry ORM model — maps to domain/provider_registry.ProviderRegistry (STORY-7+)."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TimestampMixin


class ProviderRegistryModel(Base, TimestampMixin):
    __tablename__ = "provider_registry"
    __table_args__ = (
        sa.UniqueConstraint(
            "provider_name",
            "provider_version",
            name="uq_provider_registry_name_version",
        ),
        sa.Index("ix_provider_registry_provider_name", "provider_name"),
        sa.Index("ix_provider_registry_enabled", "enabled"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    provider_name: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    provider_version: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    enabled: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.false())
