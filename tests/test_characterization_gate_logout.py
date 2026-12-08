"""Characterization tests: pin current behaviour of the channel gate and /logout handler.

Written against the pre-L3 code (PR2 commit 1) and must keep passing after the move.
Telegram objects are replaced by fakes; no network is used.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

from aiogram import Router
from aiogram.types import Message

from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate
from storyfetch.presentation.bot.channel_gate import ensure_channel_gate_access
from storyfetch.presentation.bot.handlers.logout import create_logout_router


class _Message:
    def __init__(self, *, from_user: object | None, bot: object | None, text: str = "") -> None:
        self.from_user = from_user
        self.bot = bot
        self.text = text
        self.answer = AsyncMock()


def _echo_t(key: str, **_: Any) -> str:
    return f"T:{key}"


def _gate(gate_id: int | None, name: str) -> ChannelGate:
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    return ChannelGate(
        id=gate_id,
        chat_id=-100,
        chat_username=name,
        invite_url=f"https://t.me/{name}",
        title=name,
        enabled=True,
        sort_order=0,
        created_at=now,
        updated_at=now,
    )


async def test_gate_returns_false_without_user_or_bot() -> None:
    services = SimpleNamespace(channel_gate=AsyncMock())
    no_user = _Message(from_user=None, bot=object())
    no_bot = _Message(from_user=SimpleNamespace(id=1), bot=None)

    assert (
        await ensure_channel_gate_access(cast(Message, no_user), services=services, t=_echo_t)
        is False
    )
    assert (
        await ensure_channel_gate_access(cast(Message, no_bot), services=services, t=_echo_t)
        is False
    )
    services.channel_gate.check_user_access.assert_not_called()
    no_user.answer.assert_not_called()
    no_bot.answer.assert_not_called()


async def test_gate_allows_subscribed_user_without_answer() -> None:
    bot = object()
    check = AsyncMock(return_value=SimpleNamespace(allowed=True, missing_gates=[]))
    services = SimpleNamespace(channel_gate=SimpleNamespace(check_user_access=check))
    message = _Message(from_user=SimpleNamespace(id=42), bot=bot)

    assert (
        await ensure_channel_gate_access(cast(Message, message), services=services, t=_echo_t)
        is True
    )
    check.assert_awaited_once_with(bot, 42)
    message.answer.assert_not_called()


async def test_gate_blocks_and_answers_with_join_keyboard() -> None:
    gates = [_gate(7, "alpha"), _gate(None, "beta")]
    check = AsyncMock(return_value=SimpleNamespace(allowed=False, missing_gates=gates))
    services = SimpleNamespace(channel_gate=SimpleNamespace(check_user_access=check))
    message = _Message(from_user=SimpleNamespace(id=5), bot=object())

    assert (
        await ensure_channel_gate_access(cast(Message, message), services=services, t=_echo_t)
        is False
    )

    message.answer.assert_awaited_once()
    args, kwargs = message.answer.call_args
    assert args == ("T:channel-gate-blocked",)
    keyboard = kwargs["reply_markup"]
    # Button text is "<join label>: <display name>". A gate without an id gets no button
    # (observed on the pre-L3 code; flagged in the PR body, not changed here).
    texts = [button.text for row in keyboard.inline_keyboard for button in row]
    assert texts == ["T:button-join-channel: alpha"]


def _logout_callback() -> Any:
    router: Router = create_logout_router()
    assert router.name == "logout"
    return router.message.handlers[0].callback


async def test_logout_without_from_user_does_nothing() -> None:
    services = SimpleNamespace()
    message = _Message(from_user=None, bot=None)

    await _logout_callback()(message, services, _echo_t)

    message.answer.assert_not_called()


async def test_logout_without_known_user_reports_no_session() -> None:
    bootstrap = SimpleNamespace(get_by_telegram_user_id=AsyncMock(return_value=None))
    services = SimpleNamespace(user_bootstrap=bootstrap, logout=AsyncMock())
    message = _Message(from_user=SimpleNamespace(id=9), bot=None)

    await _logout_callback()(message, services, _echo_t)

    bootstrap.get_by_telegram_user_id.assert_awaited_once_with(9)
    message.answer.assert_awaited_once_with("T:logout-no-session")
    services.logout.logout_user.assert_not_called()


async def test_logout_runs_service_and_reports_result_key() -> None:
    user = SimpleNamespace(id=3)
    bootstrap = SimpleNamespace(get_by_telegram_user_id=AsyncMock(return_value=user))
    logout_service = SimpleNamespace(
        logout_user=AsyncMock(return_value=SimpleNamespace(message_key="logout-done"))
    )
    services = SimpleNamespace(user_bootstrap=bootstrap, logout=logout_service)
    message = _Message(from_user=SimpleNamespace(id=9), bot=None)

    await _logout_callback()(message, services, _echo_t)

    logout_service.logout_user.assert_awaited_once_with(user_id=3)
    assert [c.args for c in message.answer.await_args_list] == [
        ("T:logout-start",),
        ("T:logout-done",),
    ]
