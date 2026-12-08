"""Login handlers — wizard message editing (no DB, no real aiogram dispatch loop)."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

from storyfetch.modules.account.application.login import (
    LoginCompleteResult,
    LoginFailedResult,
    LoginPhoneResult,
    LoginStep,
)
from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.presentation.bot.handlers.login import begin_login, create_login_router


def _t(key: str, **_: object) -> str:
    return key


def _handlers() -> dict[str, Any]:
    router = create_login_router()
    return {h.callback.__name__: h.callback for h in router.message.handlers}


def _message(*, text: str | None = None, contact: object | None = None) -> SimpleNamespace:
    msg = MagicMock(spec=Message)
    msg.answer = AsyncMock(return_value=SimpleNamespace(message_id=555))
    msg.bot = MagicMock()
    msg.bot.edit_message_text = AsyncMock()
    msg.chat = SimpleNamespace(id=42)
    msg.from_user = SimpleNamespace(
        id=100,
        username="prober",
        first_name="Pro",
        last_name=None,
        language_code="en",
        is_bot=False,
        is_premium=None,
        added_to_attachment_menu=None,
    )
    msg.text = text
    msg.contact = contact
    return msg


def _state(*, data: dict[str, Any] | None = None) -> Any:
    return SimpleNamespace(
        set_state=AsyncMock(),
        clear=AsyncMock(),
        get_data=AsyncMock(return_value=data or {}),
        update_data=AsyncMock(),
    )


def _services(**login_overrides: object) -> SimpleNamespace:
    login = SimpleNamespace(
        start_login=AsyncMock(),
        submit_phone=AsyncMock(),
        submit_code=AsyncMock(),
        submit_password=AsyncMock(),
    )
    for key, value in login_overrides.items():
        setattr(login, key, value)
    user_bootstrap = SimpleNamespace(
        ensure_user=AsyncMock(return_value=SimpleNamespace(id=1, telegram_user_id=100)),
        get_by_telegram_user_id=AsyncMock(return_value=SimpleNamespace(id=1, telegram_user_id=100)),
    )
    return SimpleNamespace(login=login, user_bootstrap=user_bootstrap)


@pytest.mark.asyncio
async def test_begin_login_sends_contact_request_with_keyboard() -> None:
    message = _message()
    state = _state()
    services = _services(
        start_login=AsyncMock(return_value=SimpleNamespace(message_key="login-start"))
    )

    await begin_login(
        cast(Any, message),
        from_user=message.from_user,
        services=services,
        t=_t,
        state=cast(Any, state),
    )

    state.clear.assert_awaited_once()
    state.set_state.assert_awaited_once()
    message.answer.assert_awaited_once()
    _, kwargs = message.answer.call_args
    assert kwargs["reply_markup"] is not None


@pytest.mark.asyncio
async def test_begin_login_uses_explicit_from_user_not_message_from_user() -> None:
    """Regression: when called as begin_login(callback.message, ...), message.from_user
    is the BOT (it sent that message) — the real clicking user must come from
    the explicit `from_user` kwarg (callback.from_user), never message.from_user."""
    message = _message()
    message.from_user = SimpleNamespace(
        id=8925499913,  # the bot's own id — must NOT end up in ensure_user
        username="StoryFetchBot",
        first_name="Story Fetch",
        last_name=None,
        language_code=None,
        is_bot=True,
        is_premium=None,
        added_to_attachment_menu=None,
    )
    real_clicking_user = SimpleNamespace(
        id=2013802500,
        username="prober",
        first_name="Pro",
        last_name=None,
        language_code="en",
        is_bot=False,
        is_premium=None,
        added_to_attachment_menu=None,
    )
    state = _state()
    services = _services(
        start_login=AsyncMock(return_value=SimpleNamespace(message_key="login-start"))
    )

    await begin_login(
        cast(Any, message),
        from_user=cast(Any, real_clicking_user),
        services=services,
        t=_t,
        state=cast(Any, state),
    )

    services.user_bootstrap.ensure_user.assert_awaited_once()
    snapshot = services.user_bootstrap.ensure_user.call_args[0][0]
    assert snapshot.telegram_user_id == 2013802500


@pytest.mark.asyncio
async def test_begin_login_already_active_sends_plain_message_no_state_change() -> None:
    message = _message()
    state = _state()
    services = _services(
        start_login=AsyncMock(return_value=SimpleNamespace(message_key="login-already-active"))
    )

    await begin_login(
        cast(Any, message),
        from_user=message.from_user,
        services=services,
        t=_t,
        state=cast(Any, state),
    )

    state.set_state.assert_not_awaited()
    message.answer.assert_awaited_once_with("login-already-active")


@pytest.mark.asyncio
async def test_contact_shared_success_stores_wizard_message_id() -> None:
    handler = _handlers()["on_contact_shared"]
    message = _message(contact=SimpleNamespace(phone_number="998881234567"))
    state = _state()
    services = _services(
        submit_phone=AsyncMock(return_value=LoginPhoneResult(step=LoginStep.NEED_CODE))
    )

    await handler(message, services, _t, state)

    message.answer.assert_awaited_once()
    state.set_state.assert_awaited_once()
    state.update_data.assert_awaited_once_with(wizard_message_id=555)


@pytest.mark.asyncio
async def test_contact_shared_normalizes_phone_with_plus_prefix() -> None:
    handler = _handlers()["on_contact_shared"]
    message = _message(contact=SimpleNamespace(phone_number="998881234567"))
    state = _state()
    submit_phone = AsyncMock(return_value=LoginPhoneResult(step=LoginStep.NEED_CODE))
    services = _services(submit_phone=submit_phone)

    await handler(message, services, _t, state)

    _, kwargs = submit_phone.call_args
    assert kwargs["phone_number"] == "+998881234567"


@pytest.mark.asyncio
async def test_contact_shared_failure_clears_state_and_removes_keyboard() -> None:
    handler = _handlers()["on_contact_shared"]
    message = _message(contact=SimpleNamespace(phone_number="+998881234567"))
    state = _state()
    services = _services(
        submit_phone=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_PHONE, reason="30", message_key="login-flood-wait"
            )
        )
    )

    await handler(message, services, _t, state)

    state.clear.assert_awaited_once()
    state.update_data.assert_not_awaited()
    message.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_code_submitted_success_edits_wizard_message_and_clears_state() -> None:
    handler = _handlers()["on_code_submitted"]
    message = _message(text="12345")
    state = _state(data={"wizard_message_id": 555})
    now = datetime.now(UTC)
    session = Session(
        id=1,
        owner_type=SessionOwnerType.USER,
        owner_id=1,
        encrypted_session="enc",
        risk_tier=SessionRiskTier.NORMAL,
        capabilities=[],
        status=SessionStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )
    services = _services(
        submit_code=AsyncMock(
            return_value=LoginCompleteResult(step=LoginStep.COMPLETED, session=session)
        )
    )

    await handler(message, services, _t, state)

    state.clear.assert_awaited_once()
    message.bot.edit_message_text.assert_awaited_once()
    _, kwargs = message.bot.edit_message_text.call_args
    assert kwargs["message_id"] == 555
    message.answer.assert_not_awaited()


@pytest.mark.asyncio
async def test_code_submitted_invalid_code_keeps_waiting_for_code() -> None:
    handler = _handlers()["on_code_submitted"]
    message = _message(text="00000")
    state = _state(data={"wizard_message_id": 555})
    services = _services(
        submit_code=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_CODE, reason="invalid_code", message_key="login-code-invalid"
            )
        )
    )

    await handler(message, services, _t, state)

    state.set_state.assert_not_awaited()
    state.clear.assert_not_awaited()
    message.bot.edit_message_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_code_submitted_password_required_moves_to_waiting_password() -> None:
    handler = _handlers()["on_code_submitted"]
    message = _message(text="12345")
    state = _state(data={"wizard_message_id": 555})
    services = _services(
        submit_code=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_PASSWORD,
                reason="password_required",
                message_key="login-password-required",
            )
        )
    )

    await handler(message, services, _t, state)

    state.set_state.assert_awaited_once()
    state.clear.assert_not_awaited()
    message.bot.edit_message_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_code_submitted_expired_clears_state_and_tells_user_to_restart() -> None:
    handler = _handlers()["on_code_submitted"]
    message = _message(text="12345")
    state = _state(data={"wizard_message_id": 555})
    services = _services(
        submit_code=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_PHONE, reason="code_expired", message_key="login-code-expired"
            )
        )
    )

    await handler(message, services, _t, state)

    state.clear.assert_awaited_once()
    message.bot.edit_message_text.assert_awaited_once_with(
        "login-code-expired", chat_id=42, message_id=555
    )


@pytest.mark.asyncio
async def test_password_submitted_invalid_stays_in_waiting_password() -> None:
    handler = _handlers()["on_password_submitted"]
    message = _message(text="wrong")
    state = _state(data={"wizard_message_id": 555})
    services = _services(
        submit_password=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_PASSWORD,
                reason="password_invalid",
                message_key="login-password-invalid",
            )
        )
    )

    await handler(message, services, _t, state)

    state.clear.assert_not_awaited()
    message.bot.edit_message_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_edit_wizard_message_falls_back_to_new_message_when_stale() -> None:
    handler = _handlers()["on_code_submitted"]
    message = _message(text="00000")
    state = _state(data={"wizard_message_id": 555})
    message.bot.edit_message_text.side_effect = TelegramBadRequest(
        method=cast(Any, SimpleNamespace()), message="message to edit not found"
    )
    services = _services(
        submit_code=AsyncMock(
            return_value=LoginFailedResult(
                step=LoginStep.NEED_CODE, reason="invalid_code", message_key="login-code-invalid"
            )
        )
    )

    await handler(message, services, _t, state)

    message.answer.assert_awaited_once_with("login-code-invalid")
