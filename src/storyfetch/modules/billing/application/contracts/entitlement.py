"""Entitlement repository contract."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from storyfetch.modules.billing.domain.entitlement import Entitlement


class EntitlementRepository(Protocol):
    async def get_by_id(self, entitlement_id: int) -> Entitlement | None: ...

    async def get_by_user_and_key(self, user_id: int, key: str) -> Entitlement | None: ...

    async def get_active_entitlements(
        self,
        user_id: int,
        *,
        at: datetime | None = None,
    ) -> list[Entitlement]: ...

    async def add(self, entitlement: Entitlement) -> Entitlement: ...

    async def save(self, entitlement: Entitlement) -> Entitlement: ...
