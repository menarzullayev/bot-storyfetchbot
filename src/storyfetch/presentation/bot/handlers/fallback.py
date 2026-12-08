"""Catch-all callback handler — last-resort safety net (ADR: stale-keyboard fix).

Registered last in the root router. If a user taps a button whose
callback_data no other handler recognizes (e.g. a pre-migration keyboard
still cached client-side), this answers the callback so Telegram clears
the loading spinner instead of leaving it stuck until timeout.
"""

from __future__ import annotations

from typing import Any

from aiogram import Router
from aiogram.types import CallbackQuery

from storyfetch.shared.logging import EventNames, get_logger


def create_fallback_router() -> Router:
    router = Router(name="fallback")
    logger = get_logger("storyfetch.presentation.bot")

    @router.callback_query()
    async def on_unhandled_callback(callback: CallbackQuery, t: Any) -> None:
        logger.warning(
            event=EventNames.CALLBACK_STALE_RECEIVED,
            callback_data=callback.data,
            telegram_user_id=callback.from_user.id if callback.from_user else None,
        )
        await callback.answer(t("callback-stale-toast"), show_alert=False)

    return router
