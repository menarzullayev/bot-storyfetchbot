"""Payment aggregate — money movement only (STORY-15, ADR-043..045).

Rules:
- Payment is NOT subscription, entitlement, or plan (ADR-043).
- Completion does NOT auto-grant premium — Subscription/Entitlement chain (ADR-044).
- Provider-specific fields live in ``metadata`` JSON only (ADR-045).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any


class PaymentProvider(StrEnum):
    TELEGRAM_STARS = "telegram_stars"
    P2P = "p2p"
    CLICK = "click"
    PAYME = "payme"
    CRYPTO = "crypto"
    MANUAL = "manual"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class PaymentStatusTransitionError(ValueError):
    """Raised when a payment lifecycle transition is not allowed."""


@dataclass(slots=True)
class Payment:
    """Payment record — provider, amount, status; no entitlements attached."""

    id: int | None
    user_id: int
    provider: PaymentProvider
    amount: Decimal
    currency: str
    status: PaymentStatus
    external_reference: str | None
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    def verify(self) -> None:
        if self.status != PaymentStatus.PENDING:
            msg = f"Cannot verify payment while status is {self.status.value}"
            raise PaymentStatusTransitionError(msg)
        self.status = PaymentStatus.VERIFIED
        self._touch()

    def complete(self) -> None:
        if self.status not in (PaymentStatus.PENDING, PaymentStatus.VERIFIED):
            msg = f"Cannot complete payment while status is {self.status.value}"
            raise PaymentStatusTransitionError(msg)
        self.status = PaymentStatus.COMPLETED
        self._touch()

    def fail(self) -> None:
        if self.status not in (PaymentStatus.PENDING, PaymentStatus.VERIFIED):
            msg = f"Cannot fail payment while status is {self.status.value}"
            raise PaymentStatusTransitionError(msg)
        self.status = PaymentStatus.FAILED
        self._touch()

    def cancel(self) -> None:
        if self.status not in (PaymentStatus.PENDING, PaymentStatus.VERIFIED):
            msg = f"Cannot cancel payment while status is {self.status.value}"
            raise PaymentStatusTransitionError(msg)
        self.status = PaymentStatus.CANCELLED
        self._touch()

    def expire(self) -> None:
        if self.status != PaymentStatus.PENDING:
            msg = f"Cannot expire payment while status is {self.status.value}"
            raise PaymentStatusTransitionError(msg)
        self.status = PaymentStatus.EXPIRED
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
