"""Sessions handlers — direct unit tests (no DB, no real aiogram dispatch loop)."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.types import Message

from storyfetch.modules.session.application.sessions_screen import SessionDetail
from storyfetch.modules.session.domain.session import SessionRiskTier, SessionStatus
from storyfetch.presentation.bot.handlers import sessions as sessions_module
from storyfetch.presentation.bot.handlers.sessions import create_sessions_router
from storyfetch.presentation.bot.keyboards.common import (
    SESSION_ADD,
    SESSION_VIEW_PREFIX,
    SESSIONS_LIST,
    SETTINGS_SESSIONS,
    session_delete_callback,
    session_reconnect_callback,
    session_remove_callback,
    session_view_callback,
)


def _t(key: str, **_: object) -> str:
    return key


def _handlers() -> dict[str, Any]:
    router = create_sessions_router()
    return {h.callback.__name__: h.callback for h in router.callback_query.handlers}


def _callback(*, data: str, telegram_user_id: int = 1808327630) -> SimpleNamespace:
    message = MagicMock(spec=Message)
    message.edit_text = AsyncMock()
    message.answer = AsyncMock()
    return SimpleNamespace(
        data=data,
        from_user=SimpleNamespace(id=telegram_user_id),
        message=message,
        answer=AsyncMock(),
    )


def _services(**overrides: object) -> SimpleNamespace:
    sessions_screen = SimpleNamespace(
        list_for_user=AsyncMock(return_value=[]),
        get_detail=AsyncMock(return_value=None),
        remove=AsyncMock(return_value=True),
    )
    for key, value in overrides.items():
        setattr(sessions_screen, key, value)
    return SimpleNamespace(sessions_screen=sessions_screen)


def _detail(**overrides: object) -> SessionDetail:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "session_id": 42,
        "risk_tier": SessionRiskTier.NORMAL,
        "status": SessionStatus.ACTIVE,
        "capabilities": ["download"],
        "created_at": now,
        "updated_at": now,
        "health_score": None,
        "success_rate": None,
        "last_used_at": None,
        "cooldown_until": None,
    }
    data.update(overrides)
    return SessionDetail(**data)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_open_sessions_edits_message_with_list() -> None:
    handler = _handlers()["on_open_sessions"]
    callback = _callback(data=SETTINGS_SESSIONS)
    services = _services()

    await handler(callback, services, _t)

    callback.answer.assert_awaited_once()
    services.sessions_screen.list_for_user.assert_awaited_once_with(telegram_user_id=1808327630)
    callback.message.edit_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_back_to_sessions_list_renders_list_again() -> None:
    handler = _handlers()["on_back_to_sessions_list"]
    callback = _callback(data=SESSIONS_LIST)
    services = _services()

    await handler(callback, services, _t)

    services.sessions_screen.list_for_user.assert_awaited_once()
    callback.message.edit_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_view_session_shows_detail_for_owned_session() -> None:
    handler = _handlers()["on_view_session"]
    callback = _callback(data=session_view_callback(42))
    services = _services(get_detail=AsyncMock(return_value=_detail()))

    await handler(callback, services, _t, "en")

    services.sessions_screen.get_detail.assert_awaited_once_with(
        telegram_user_id=1808327630, session_id=42
    )
    callback.message.edit_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_view_session_shows_not_found_for_missing_session() -> None:
    handler = _handlers()["on_view_session"]
    callback = _callback(data=session_view_callback(999))
    services = _services(get_detail=AsyncMock(return_value=None))

    await handler(callback, services, _t, "en")

    callback.message.edit_text.assert_awaited_once_with("session-not-found")


@pytest.mark.asyncio
async def test_view_session_handles_malformed_callback_data() -> None:
    handler = _handlers()["on_view_session"]
    callback = _callback(data=f"{SESSION_VIEW_PREFIX}not-a-number")
    services = _services()

    await handler(callback, services, _t, "en")

    services.sessions_screen.get_detail.assert_not_awaited()
    callback.message.edit_text.assert_awaited_once_with("callback-stale-toast")


@pytest.mark.asyncio
async def test_request_session_removal_shows_confirm_without_deleting() -> None:
    handler = _handlers()["on_request_session_removal"]
    callback = _callback(data=session_remove_callback(7))

    await handler(callback, _t)

    callback.message.edit_text.assert_awaited_once()
    _, kwargs = callback.message.edit_text.call_args
    markup = kwargs["reply_markup"]
    callbacks = {btn.callback_data for row in markup.inline_keyboard for btn in row}
    assert session_delete_callback(7) in callbacks
    assert session_view_callback(7) in callbacks  # cancel goes back to detail


@pytest.mark.asyncio
async def test_confirm_session_removal_calls_remove_and_shows_success() -> None:
    handler = _handlers()["on_confirm_session_removal"]
    callback = _callback(data=session_delete_callback(7))
    services = _services(remove=AsyncMock(return_value=True))

    await handler(callback, services, _t)

    services.sessions_screen.remove.assert_awaited_once_with(
        telegram_user_id=1808327630, session_id=7
    )
    callback.message.answer.assert_awaited_once_with("session-remove-success")
    services.sessions_screen.list_for_user.assert_awaited_once()


@pytest.mark.asyncio
async def test_confirm_session_removal_handles_failure() -> None:
    handler = _handlers()["on_confirm_session_removal"]
    callback = _callback(data=session_delete_callback(7))
    services = _services(remove=AsyncMock(return_value=False))

    await handler(callback, services, _t)

    callback.message.answer.assert_awaited_once_with("session-remove-failed")


@pytest.mark.asyncio
async def test_reconnect_session_invokes_begin_login(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_begin_login = AsyncMock()
    monkeypatch.setattr(sessions_module, "begin_login", fake_begin_login)
    handler = _handlers()["on_reconnect_session"]
    callback = _callback(data=session_reconnect_callback(3))
    services = _services()
    state = AsyncMock()

    await handler(callback, services, _t, state)

    fake_begin_login.assert_awaited_once_with(
        callback.message, from_user=callback.from_user, services=services, t=_t, state=state
    )


@pytest.mark.asyncio
async def test_add_session_invokes_begin_login(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_begin_login = AsyncMock()
    monkeypatch.setattr(sessions_module, "begin_login", fake_begin_login)
    handler = _handlers()["on_add_session"]
    callback = _callback(data=SESSION_ADD)
    services = _services()
    state = AsyncMock()

    await handler(callback, services, _t, state)

    fake_begin_login.assert_awaited_once_with(
        callback.message, from_user=callback.from_user, services=services, t=_t, state=state
    )
