"""Subscription aggregate — access period only (STORY-16, ADR-046..048).

Rules:
- Subscription is NOT entitlement — no limits on this aggregate (ADR-046, ADR-047).
- May link to a payment via ``source_payment_id`` but is not payment (ADR-048).
- One ACTIVE subscription per user is enforced in service layer, not DB.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class SubscriptionStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"


class SubscriptionStatusTransitionError(ValueError):
    """Raised when a subscription lifecycle transition is not allowed."""


@dataclass(slots=True)
class Subscription:
    """Managed subscription — plan, access period, optional payment origin."""

    id: int | None
    user_id: int
    plan_code: str
    status: SubscriptionStatus
    started_at: datetime
    expires_at: datetime
    source_payment_id: int | None
    created_at: datetime
    updated_at: datetime

    def activate(self) -> None:
        if self.status not in (SubscriptionStatus.PENDING, SubscriptionStatus.SUSPENDED):
            msg = f"Cannot activate subscription while status is {self.status.value}"
            raise SubscriptionStatusTransitionError(msg)
        self.status = SubscriptionStatus.ACTIVE
        self._touch()

    def expire(self) -> None:
        if self.status != SubscriptionStatus.ACTIVE:
            msg = f"Cannot expire subscription while status is {self.status.value}"
            raise SubscriptionStatusTransitionError(msg)
        self.status = SubscriptionStatus.EXPIRED
        self._touch()

    def cancel(self) -> None:
        if self.status not in (SubscriptionStatus.PENDING, SubscriptionStatus.ACTIVE):
            msg = f"Cannot cancel subscription while status is {self.status.value}"
            raise SubscriptionStatusTransitionError(msg)
        self.status = SubscriptionStatus.CANCELLED
        self._touch()

    def suspend(self) -> None:
        if self.status != SubscriptionStatus.ACTIVE:
            msg = f"Cannot suspend subscription while status is {self.status.value}"
            raise SubscriptionStatusTransitionError(msg)
        self.status = SubscriptionStatus.SUSPENDED
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
