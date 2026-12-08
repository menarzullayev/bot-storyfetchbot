"""Entitlement ORM model — maps to domain/entitlement.Entitlement via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TimestampMixin


class EntitlementModel(Base, TimestampMixin):
    __tablename__ = "entitlements"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_entitlements_user_id",
            ondelete="CASCADE",
        ),
        sa.Index("ix_entitlements_user_id_key", "user_id", "key"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    key: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    value: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
