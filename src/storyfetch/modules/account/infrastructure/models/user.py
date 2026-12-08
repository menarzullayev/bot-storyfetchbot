"""User ORM model — maps to domain/user.User via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.account.domain.user import UserStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TelegramUserId, TimestampMixin, str_enum


class UserModel(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (
        sa.UniqueConstraint("telegram_user_id", name="uq_users_telegram_user_id"),
        sa.Index("ix_users_status", "status"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    telegram_user_id: Mapped[int] = mapped_column(
        TelegramUserId,
        nullable=False,
        index=True,
    )
    username: Mapped[str | None] = mapped_column(
        sa.String(255),
        nullable=True,
        doc="Informational snapshot only — not indexed; telegram_user_id is canonical.",
    )
    first_name: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    last_name: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    language: Mapped[str] = mapped_column(
        sa.String(8),
        nullable=False,
        server_default="en",
        doc="NOT NULL; default en until onboarding selects uz/ru/en.",
    )
    status: Mapped[UserStatus] = mapped_column(
        str_enum(UserStatus),
        nullable=False,
        server_default=UserStatus.ACTIVE,
    )
    language_code: Mapped[str | None] = mapped_column(
        sa.String(16),
        nullable=True,
        doc="Raw Telegram IETF language tag from Bot API.",
    )
    is_premium: Mapped[bool | None] = mapped_column(sa.Boolean, nullable=True)
    is_bot: Mapped[bool] = mapped_column(
        sa.Boolean,
        nullable=False,
        server_default=sa.false(),
    )
    added_to_attachment_menu: Mapped[bool | None] = mapped_column(sa.Boolean, nullable=True)
    last_start_payload: Mapped[str | None] = mapped_column(
        sa.String(64),
        nullable=True,
        doc="Last /start deep-link argument.",
    )
    first_start_payload: Mapped[str | None] = mapped_column(
        sa.String(64),
        nullable=True,
        doc="First non-empty /start deep-link (attribution).",
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
    first_download_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
        doc="First successful story download — progressive onboarding milestone.",
    )
