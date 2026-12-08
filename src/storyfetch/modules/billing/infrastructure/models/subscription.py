"""Subscription ORM model — maps to domain/subscription.Subscription via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.billing.domain.subscription import SubscriptionStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TimestampMixin, str_enum


class SubscriptionModel(Base, TimestampMixin):
    __tablename__ = "subscriptions"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_subscriptions_user_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_payment_id"],
            ["payments.id"],
            name="fk_subscriptions_source_payment_id",
            ondelete="SET NULL",
        ),
        sa.Index("ix_subscriptions_user_id", "user_id"),
        sa.Index("ix_subscriptions_status", "status"),
        sa.Index("ix_subscriptions_expires_at", "expires_at"),
        sa.Index("ix_subscriptions_plan_code", "plan_code"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    plan_code: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    status: Mapped[SubscriptionStatus] = mapped_column(
        str_enum(SubscriptionStatus),
        nullable=False,
        server_default=SubscriptionStatus.PENDING,
    )
    started_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    source_payment_id: Mapped[int | None] = mapped_column(BigIntPK, nullable=True)
