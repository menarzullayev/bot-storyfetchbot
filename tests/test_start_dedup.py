"""Repeated /start must not leave duplicate live keyboards in the chat (P2 fix)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from aiogram.exceptions import TelegramBadRequest

from storyfetch.presentation.bot.handlers.start import create_start_router


def _cmd_start_handler() -> Any:
    router = create_start_router()
    return router.message.handlers[0].callback


def _message(*, previous_message_id: int | None, sent_message_id: int = 555) -> Any:
    bot = SimpleNamespace(edit_message_reply_markup=AsyncMock())
    message = SimpleNamespace(
        from_user=SimpleNamespace(
            id=2013802500,
            first_name="Pro",
            last_name=None,
            username="NarzullayevPro",
            language_code="en",
            is_bot=False,
            is_premium=None,
            added_to_attachment_menu=None,
        ),
        chat=SimpleNamespace(id=2013802500),
        bot=bot,
        answer=AsyncMock(return_value=SimpleNamespace(message_id=sent_message_id)),
    )
    services = SimpleNamespace(
        user_bootstrap=SimpleNamespace(
            get_by_telegram_user_id=AsyncMock(return_value=None),
            ensure_user=AsyncMock(),
        )
    )
    bot_settings = SimpleNamespace(updates_channel_url="")
    container = SimpleNamespace(settings=SimpleNamespace(bot=bot_settings))
    previous_data = (
        {} if previous_message_id is None else {"onboarding_message_id": previous_message_id}
    )
    state = SimpleNamespace(
        get_data=AsyncMock(return_value=previous_data),
        update_data=AsyncMock(),
    )
    command = SimpleNamespace(args=None)

    def t(key: str, **_: object) -> str:
        return key

    return message, services, container, state, command, t


@pytest.mark.asyncio
async def test_first_start_does_not_touch_any_previous_message() -> None:
    handler = _cmd_start_handler()
    message, services, container, state, command, t = _message(previous_message_id=None)

    await handler(
        message=message,
        command=command,
        services=services,
        container=container,
        t=t,
        locale="en",
        state=state,
    )

    message.bot.edit_message_reply_markup.assert_not_awaited()
    message.answer.assert_awaited_once()
    state.update_data.assert_awaited_once_with(onboarding_message_id=555)


@pytest.mark.asyncio
async def test_second_start_strips_keyboard_from_previous_onboarding_message() -> None:
    handler = _cmd_start_handler()
    message, services, container, state, command, t = _message(
        previous_message_id=192, sent_message_id=194
    )

    await handler(
        message=message,
        command=command,
        services=services,
        container=container,
        t=t,
        locale="en",
        state=state,
    )

    message.bot.edit_message_reply_markup.assert_awaited_once_with(
        chat_id=2013802500,
        message_id=192,
        reply_markup=None,
    )
    message.answer.assert_awaited_once()
    state.update_data.assert_awaited_once_with(onboarding_message_id=194)


@pytest.mark.asyncio
async def test_second_start_survives_already_gone_previous_message() -> None:
    handler = _cmd_start_handler()
    message, services, container, state, command, t = _message(previous_message_id=192)
    message.bot.edit_message_reply_markup = AsyncMock(
        side_effect=TelegramBadRequest(
            method=cast(Any, SimpleNamespace()), message="message to edit not found"
        )
    )

    await handler(
        message=message,
        command=command,
        services=services,
        container=container,
        t=t,
        locale="en",
        state=state,
    )

    message.answer.assert_awaited_once()
