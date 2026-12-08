"""Records every incoming Telegram update as proof that Telegram is reachable (0008.11c)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from storyfetch.runtime.health import Readiness


class TelegramActivityMiddleware(BaseMiddleware):
    def __init__(self, readiness: Readiness) -> None:
        self._readiness = readiness

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        self._readiness.record_telegram_ok()
        return await handler(event, data)
