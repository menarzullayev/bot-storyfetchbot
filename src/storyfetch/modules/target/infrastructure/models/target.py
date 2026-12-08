"""Target ORM model — maps to domain/target.Target via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.target.domain.target import TargetEntityType, TargetStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TelegramUserId, TimestampMixin, str_enum


class TargetModel(Base, TimestampMixin):
    __tablename__ = "targets"
    __table_args__ = (
        sa.UniqueConstraint(
            "entity_type",
            "telegram_user_id",
            name="uq_targets_entity_type_telegram_user_id",
        ),
        sa.Index("ix_targets_entity_type", "entity_type"),
        sa.Index("ix_targets_status", "status"),
        sa.Index("ix_targets_last_check_at", "last_check_at"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    entity_type: Mapped[TargetEntityType] = mapped_column(
        str_enum(TargetEntityType),
        nullable=False,
        server_default=TargetEntityType.TELEGRAM_USER,
    )
    telegram_user_id: Mapped[int] = mapped_column(TelegramUserId, nullable=False)
    username: Mapped[str | None] = mapped_column(
        sa.String(255),
        nullable=True,
        doc="Informational snapshot — not indexed.",
    )
    title: Mapped[str | None] = mapped_column(
        sa.String(512),
        nullable=True,
        doc="Display title snapshot — not indexed.",
    )
    last_story_id: Mapped[int | None] = mapped_column(BigIntPK, nullable=True)
    last_story_date: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
    last_check_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
    status: Mapped[TargetStatus] = mapped_column(
        str_enum(TargetStatus),
        nullable=False,
        server_default=TargetStatus.ACTIVE,
    )
