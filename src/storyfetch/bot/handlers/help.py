"""Help command handler."""

from __future__ import annotations

from typing import Any

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message


def create_help_router() -> Router:
    router = Router(name="help")

    @router.message(Command("help"))
    async def cmd_help(message: Message, t: Any) -> None:
        await message.answer(t("help-text"))

    return router
