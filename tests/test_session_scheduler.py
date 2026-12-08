"""Cooldown reactivation skips a session that has no metrics row yet."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from storyfetch.modules.session.application.session_scheduler import SessionSchedulerService


class _Sessions:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    async def list_by_status(self, status: object) -> list[Any]:
        return self._rows


class _Metrics:
    async def get_by_session_id(self, session_id: int) -> None:
        return None


class _Uow:
    def __init__(self, rows: list[Any]) -> None:
        self.sessions = _Sessions(rows)
        self.session_metrics = _Metrics()

    async def __aenter__(self) -> _Uow:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None


async def test_cooldown_session_without_metrics_is_not_reactivated() -> None:
    uow = _Uow([SimpleNamespace(id=7)])
    service = SessionSchedulerService(
        cast(Any, None), lambda: cast(Any, uow), cast(Any, None), cast(Any, None)
    )

    assert await service.process_expired_cooldowns() == []
