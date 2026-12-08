"""Subscription repository contract."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from storyfetch.modules.billing.domain.subscription import Subscription, SubscriptionStatus


class SubscriptionRepository(Protocol):
    async def get_by_id(self, subscription_id: int) -> Subscription | None: ...

    async def get_active_subscription(
        self,
        user_id: int,
        *,
        at: datetime | None = None,
    ) -> Subscription | None: ...

    async def list_by_user(self, user_id: int) -> list[Subscription]: ...

    async def list_expiring_before(
        self,
        before: datetime,
        *,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
    ) -> list[Subscription]: ...

    async def add(self, subscription: Subscription) -> Subscription: ...

    async def save(self, subscription: Subscription) -> Subscription: ...
