"""Notification ORM model — maps to domain/notification.Notification via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.notification.domain.notification import NotificationStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, JSONPayload, TimestampMixin, str_enum


class NotificationModel(Base, TimestampMixin):
    __tablename__ = "notifications"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_notifications_user_id",
            ondelete="CASCADE",
        ),
        sa.Index("ix_notifications_user_id", "user_id"),
        sa.Index("ix_notifications_status", "status"),
        sa.Index("ix_notifications_type", "type"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    type: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(
        "payload",
        JSONPayload,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    status: Mapped[NotificationStatus] = mapped_column(
        str_enum(NotificationStatus),
        nullable=False,
        server_default=NotificationStatus.PENDING,
    )
    sent_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
