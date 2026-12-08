"""Logout command handler."""

from __future__ import annotations

from typing import Any

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from storyfetch.modules.account.application.logout import LogoutService


def create_logout_router() -> Router:
    router = Router(name="logout")

    @router.message(Command("logout"))
    async def cmd_logout(message: Message, services: Any, t: Any) -> None:
        if message.from_user is None:
            return

        user = await services.user_bootstrap.get_by_telegram_user_id(message.from_user.id)
        if user is None or user.id is None:
            await message.answer(t("logout-no-session"))
            return

        logout_service: LogoutService = services.logout
        await message.answer(t("logout-start"))
        result = await logout_service.logout_user(user_id=user.id)
        await message.answer(t(result.message_key))

    return router
