"""Payment ORM model — maps to domain/payment.Payment via repositories (STORY-7+)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.billing.domain.payment import PaymentProvider, PaymentStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, JSONPayload, TimestampMixin, str_enum


class PaymentModel(Base, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_payments_user_id",
            ondelete="CASCADE",
        ),
        sa.Index("ix_payments_user_id", "user_id"),
        sa.Index("ix_payments_status", "status"),
        sa.Index("ix_payments_provider", "provider"),
        sa.Index("ix_payments_external_reference", "external_reference"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    provider: Mapped[PaymentProvider] = mapped_column(str_enum(PaymentProvider), nullable=False)
    amount: Mapped[Decimal] = mapped_column(sa.Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(sa.String(16), nullable=False)
    status: Mapped[PaymentStatus] = mapped_column(
        str_enum(PaymentStatus),
        nullable=False,
        server_default=PaymentStatus.PENDING,
    )
    external_reference: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONPayload,
        nullable=False,
        default=dict,
        server_default="{}",
    )
