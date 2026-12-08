"""E2E probe capture — incoming Updates + outgoing API messages (JSONL)."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.methods import EditMessageText, SendMessage
from aiogram.types import Message, TelegramObject, Update

_OUTGOING_METHODS = (SendMessage, EditMessageText)


class E2eCaptureMiddleware(BaseMiddleware):
    """Kiruvchi aiogram Update larni JSONL ga yozish."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Update):
            self._append(self._path, event.model_dump(mode="json"))
        return await handler(event, data)

    @staticmethod
    def _append(path: Path, payload: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


class E2eOutgoingCaptureMiddleware(BaseRequestMiddleware):
    """Bot API orqali yuborilgan xabarlarni JSONL ga yozish (SendMessage, EditMessageText)."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)

    async def __call__(
        self,
        make_request: Callable[..., Awaitable[Any]],
        bot: Bot,
        method: Any,
    ) -> Any:
        result = await make_request(bot, method)
        if not isinstance(method, _OUTGOING_METHODS):
            return result
        if not isinstance(result, Message):
            return result
        envelope = {
            "_probe_capture": "outgoing",
            "method": method.__class__.__name__,
            "chat_id": getattr(method, "chat_id", None),
            "message": result.model_dump(mode="json"),
        }
        E2eCaptureMiddleware._append(self._path, envelope)
        return result


def register_e2e_outgoing_capture(bot: Bot, path: Path) -> None:
    """Bot session ga outgoing capture middleware ulash."""
    bot.session.middleware(E2eOutgoingCaptureMiddleware(path))
