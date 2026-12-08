"""LoginService — friendly error mapping for common Pyrogram failures.

No DB/network: uow_factory is faked to report "no active session", and the
userbot client is an AsyncMock raising the specific Pyrogram exception each
test cares about.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pyrogram.errors import (
    FloodWait,
    PasswordHashInvalid,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    PhoneNumberInvalid,
    SessionPasswordNeeded,
)

from storyfetch.modules.account.application.login import LoginFailedResult, LoginService, LoginStep
from storyfetch.modules.account.application.login_state import LoginState, LoginStateStore


def _uow_factory_no_active_session() -> MagicMock:
    uow = MagicMock()
    uow.sessions.list_by_owner = AsyncMock(return_value=[])
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    return MagicMock(return_value=uow)


def _service(*, client: AsyncMock) -> LoginService:
    userbot_manager = MagicMock()
    userbot_manager.create_login_client = MagicMock(return_value=client)
    return LoginService(
        uow_factory=_uow_factory_no_active_session(),
        session_storage=AsyncMock(),
        userbot_manager=userbot_manager,
        login_state=LoginStateStore(),
    )


def _fake_client() -> AsyncMock:
    client = AsyncMock()
    client.is_connected = True
    return client


@pytest.mark.asyncio
async def test_submit_phone_maps_phone_number_invalid() -> None:
    client = _fake_client()
    client.send_phone_number_code.side_effect = PhoneNumberInvalid()
    service = _service(client=client)

    result = await service.submit_phone(user_id=1, telegram_user_id=100, phone_number="+1")

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-phone-invalid"
    assert result.step == LoginStep.NEED_PHONE
    client.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_submit_phone_maps_flood_wait_with_seconds() -> None:
    client = _fake_client()
    client.send_phone_number_code.side_effect = FloodWait(30)
    service = _service(client=client)

    result = await service.submit_phone(
        user_id=1, telegram_user_id=100, phone_number="+998881234567"
    )

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-flood-wait"
    assert result.reason == "30"


@pytest.mark.asyncio
async def test_submit_phone_generic_exception_does_not_leak_to_message_key() -> None:
    client = _fake_client()
    client.send_phone_number_code.side_effect = RuntimeError("some raw transport error")
    service = _service(client=client)

    result = await service.submit_phone(
        user_id=1, telegram_user_id=100, phone_number="+998881234567"
    )

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-failed"
    # The raw text is kept on .reason for logs, but the *key* shown to users
    # is the generic one and the ftl template no longer interpolates reason.
    assert "some raw transport error" in result.reason


@pytest.mark.asyncio
async def test_submit_code_maps_phone_code_expired_to_need_phone() -> None:
    client = _fake_client()
    client.sign_in.side_effect = PhoneCodeExpired()
    service = _service(client=client)
    service._login_state.put(
        LoginState(
            telegram_user_id=100,
            user_id=1,
            phone_number="+998881234567",
            phone_code_hash="hash",
            client=client,
        )
    )

    result = await service.submit_code(telegram_user_id=100, code="12345")

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-code-expired"
    assert result.step == LoginStep.NEED_PHONE
    # Pending login must be cleaned up — retrying the same code can't work.
    assert service._login_state.get(100) is None


@pytest.mark.asyncio
async def test_submit_code_still_maps_invalid_code() -> None:
    client = _fake_client()
    client.sign_in.side_effect = PhoneCodeInvalid()
    service = _service(client=client)
    service._login_state.put(
        LoginState(
            telegram_user_id=100,
            user_id=1,
            phone_number="+998881234567",
            phone_code_hash="hash",
            client=client,
        )
    )

    result = await service.submit_code(telegram_user_id=100, code="00000")

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-code-invalid"
    assert result.step == LoginStep.NEED_CODE
    # Still pending — user gets to retry the code.
    assert service._login_state.get(100) is not None


@pytest.mark.asyncio
async def test_submit_code_still_maps_password_required() -> None:
    client = _fake_client()
    client.sign_in.side_effect = SessionPasswordNeeded()
    service = _service(client=client)
    service._login_state.put(
        LoginState(
            telegram_user_id=100,
            user_id=1,
            phone_number="+998881234567",
            phone_code_hash="hash",
            client=client,
        )
    )

    result = await service.submit_code(telegram_user_id=100, code="12345")

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-password-required"
    assert result.step == LoginStep.NEED_PASSWORD


@pytest.mark.asyncio
async def test_submit_password_maps_password_hash_invalid() -> None:
    client = _fake_client()
    client.check_password.side_effect = PasswordHashInvalid()
    service = _service(client=client)
    service._login_state.put(
        LoginState(
            telegram_user_id=100,
            user_id=1,
            phone_number="+998881234567",
            phone_code_hash="hash",
            client=client,
        )
    )

    result = await service.submit_password(telegram_user_id=100, password="wrong")

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-password-invalid"
    assert result.step == LoginStep.NEED_PASSWORD
    # Still pending — user gets to retry the password.
    assert service._login_state.get(100) is not None


@pytest.mark.asyncio
async def test_start_login_already_active_uses_dedicated_message_key() -> None:
    client = _fake_client()
    service = _service(client=client)
    uow = service._uow_factory()
    sessions_mock: Any = uow.sessions
    sessions_mock.list_by_owner = AsyncMock(return_value=[MagicMock()])

    result = await service.submit_phone(
        user_id=1, telegram_user_id=100, phone_number="+998881234567"
    )

    assert isinstance(result, LoginFailedResult)
    assert result.message_key == "login-already-active"
