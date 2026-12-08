"""Watch repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.watch.domain.watch import Watch, WatchStatus


class WatchRepository(Protocol):
    async def get_by_id(self, watch_id: int) -> Watch | None: ...

    async def get_by_user_and_target(self, user_id: int, target_id: int) -> Watch | None: ...

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: WatchStatus | None = None,
    ) -> list[Watch]: ...

    async def list_by_target(
        self,
        target_id: int,
        *,
        status: WatchStatus | None = None,
    ) -> list[Watch]: ...

    async def add(self, watch: Watch) -> Watch: ...

    async def save(self, watch: Watch) -> Watch: ...
