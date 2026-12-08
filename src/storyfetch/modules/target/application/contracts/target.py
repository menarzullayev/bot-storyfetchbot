"""Target repository contract."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from storyfetch.modules.target.domain.target import Target, TargetEntityType, TargetStatus


class TargetRepository(Protocol):
    async def get_by_id(self, target_id: int) -> Target | None: ...

    async def get_by_identity(
        self,
        entity_type: TargetEntityType,
        telegram_user_id: int,
    ) -> Target | None: ...

    async def list_due_for_check(self, before: datetime, *, limit: int = 100) -> list[Target]: ...

    async def list_by_status(self, status: TargetStatus, *, limit: int = 100) -> list[Target]: ...

    async def add(self, target: Target) -> Target: ...

    async def save(self, target: Target) -> Target: ...
