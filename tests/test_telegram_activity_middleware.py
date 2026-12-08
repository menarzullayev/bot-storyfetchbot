"""Every incoming Telegram update marks Telegram as reachable."""

from __future__ import annotations

from typing import Any, cast

from storyfetch.presentation.bot.middlewares.readiness import TelegramActivityMiddleware
from storyfetch.runtime.health import Readiness


async def test_middleware_records_update_and_calls_handler() -> None:
    readiness = Readiness(clock=lambda: 5.0)
    seen: list[object] = []

    async def handler(event: Any, data: dict[str, Any]) -> str:
        seen.append(event)
        return "handled"

    result = await TelegramActivityMiddleware(readiness)(handler, cast(Any, object()), {})

    assert result == "handled"
    assert len(seen) == 1
    readiness.set_db(True)
    assert readiness.is_ready() is True
