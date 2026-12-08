"""Login service — phone → code → optional 2FA → encrypted session (STORY-24)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from pyrogram.errors import (
    FloodWait,
    PasswordHashInvalid,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    PhoneNumberInvalid,
    SessionPasswordNeeded,
)

from storyfetch.core.logging import EventNames, StructuredLogger, get_logger
from storyfetch.db.uow import UnitOfWork
from storyfetch.domain.session import Session, SessionOwnerType, SessionStatus
from storyfetch.services.login_state import LoginState, LoginStateStore
from storyfetch.sessions.manager import SessionStorageManager
from storyfetch.userbot.exceptions import UserbotLoginError
from storyfetch.userbot.manager import UserbotManager


class LoginStep(StrEnum):
    NEED_PHONE = "need_phone"
    NEED_CODE = "need_code"
    NEED_PASSWORD = "need_password"  # noqa: S105 - login step name, not a secret
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class LoginStartResult:
    step: LoginStep
    message_key: str = "login-start"


@dataclass(frozen=True, slots=True)
class LoginPhoneResult:
    step: LoginStep
    message_key: str = "login-contact-received"


@dataclass(frozen=True, slots=True)
class LoginCompleteResult:
    step: LoginStep
    session: Session
    message_key: str = "login-success"


@dataclass(frozen=True, slots=True)
class LoginFailedResult:
    step: LoginStep
    reason: str
    message_key: str = "login-failed"


class LoginService:
    """Orchestrates Kurigram login and persists encrypted session."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        session_storage: SessionStorageManager,
        userbot_manager: UserbotManager,
        login_state: LoginStateStore,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._session_storage = session_storage
        self._userbot_manager = userbot_manager
        self._login_state = login_state
        self._logger = logger or get_logger("storyfetch.services.login")

    async def start_login(self, *, user_id: int, telegram_user_id: int) -> LoginStartResult:
        self._logger.info(
            event=EventNames.USER_LOGIN_STARTED,
            user_id=user_id,
            telegram_user_id=telegram_user_id,
        )
        active = await self._get_active_user_session(user_id)
        if active is not None:
            return LoginStartResult(step=LoginStep.COMPLETED, message_key="login-already-active")
        return LoginStartResult(step=LoginStep.NEED_PHONE)

    async def submit_phone(
        self,
        *,
        user_id: int,
        telegram_user_id: int,
        phone_number: str,
    ) -> LoginPhoneResult | LoginFailedResult:
        self._logger.info(
            event=EventNames.USER_LOGIN_STARTED,
            user_id=user_id,
            telegram_user_id=telegram_user_id,
            step="phone",
        )
        active = await self._get_active_user_session(user_id)
        if active is not None:
            return LoginFailedResult(
                step=LoginStep.COMPLETED,
                reason="already_active",
                message_key="login-already-active",
            )

        await self._cleanup_pending(telegram_user_id)
        client = self._userbot_manager.create_login_client(login_key=telegram_user_id)
        try:
            await client.connect()
            sent = await client.send_phone_number_code(phone_number)
        except PhoneNumberInvalid:
            await client.disconnect()
            return LoginFailedResult(
                step=LoginStep.NEED_PHONE,
                reason="phone_invalid",
                message_key="login-phone-invalid",
            )
        except FloodWait as exc:
            await client.disconnect()
            return LoginFailedResult(
                step=LoginStep.NEED_PHONE,
                reason=str(exc.value),
                message_key="login-flood-wait",
            )
        except Exception as exc:
            await client.disconnect()
            self._logger.error(
                event=EventNames.USER_LOGIN_FAILED,
                user_id=user_id,
                telegram_user_id=telegram_user_id,
                reason=str(exc),
            )
            return LoginFailedResult(step=LoginStep.NEED_PHONE, reason=str(exc))

        self._login_state.put(
            LoginState(
                telegram_user_id=telegram_user_id,
                user_id=user_id,
                phone_number=phone_number,
                phone_code_hash=sent.phone_code_hash,
                client=client,
            )
        )
        return LoginPhoneResult(step=LoginStep.NEED_CODE)

    async def submit_code(
        self,
        *,
        telegram_user_id: int,
        code: str,
    ) -> LoginCompleteResult | LoginFailedResult:
        state = self._login_state.get(telegram_user_id)
        if state is None:
            return LoginFailedResult(step=LoginStep.NEED_PHONE, reason="no_pending_login")

        try:
            await state.client.sign_in(
                state.phone_number,
                state.phone_code_hash,
                code,
            )
        except SessionPasswordNeeded:
            return LoginFailedResult(
                step=LoginStep.NEED_PASSWORD,
                reason="password_required",
                message_key="login-password-required",
            )
        except PhoneCodeInvalid:
            return LoginFailedResult(
                step=LoginStep.NEED_CODE,
                reason="invalid_code",
                message_key="login-code-invalid",
            )
        except PhoneCodeExpired:
            await self._finalize_failed(state, "code_expired")
            return LoginFailedResult(
                step=LoginStep.NEED_PHONE,
                reason="code_expired",
                message_key="login-code-expired",
            )
        except Exception as exc:
            await self._finalize_failed(state, str(exc))
            return LoginFailedResult(step=LoginStep.NEED_CODE, reason=str(exc))

        return await self._complete_login(state)

    async def submit_password(
        self,
        *,
        telegram_user_id: int,
        password: str,
    ) -> LoginCompleteResult | LoginFailedResult:
        state = self._login_state.get(telegram_user_id)
        if state is None:
            return LoginFailedResult(step=LoginStep.NEED_PHONE, reason="no_pending_login")

        try:
            await state.client.check_password(password)
        except PasswordHashInvalid:
            return LoginFailedResult(
                step=LoginStep.NEED_PASSWORD,
                reason="password_invalid",
                message_key="login-password-invalid",
            )
        except Exception as exc:
            await self._finalize_failed(state, str(exc))
            return LoginFailedResult(step=LoginStep.NEED_PASSWORD, reason=str(exc))

        return await self._complete_login(state)

    async def _complete_login(self, state: LoginState) -> LoginCompleteResult:
        try:
            raw_session = await state.client.export_session_string()
            session = await self._session_storage.store(
                owner_user_id=state.user_id,
                raw_session=raw_session,
            )
        except Exception as exc:
            await self._finalize_failed(state, str(exc))
            self._logger.error(
                event=EventNames.USER_LOGIN_FAILED,
                user_id=state.user_id,
                telegram_user_id=state.telegram_user_id,
                reason=str(exc),
            )
            raise UserbotLoginError(str(exc)) from exc
        finally:
            await state.client.disconnect()
            self._login_state.pop(state.telegram_user_id)

        self._logger.info(
            event=EventNames.USER_LOGIN_COMPLETED,
            user_id=state.user_id,
            telegram_user_id=state.telegram_user_id,
            session_id=session.id,
        )
        return LoginCompleteResult(step=LoginStep.COMPLETED, session=session)

    async def _finalize_failed(self, state: LoginState, reason: str) -> None:
        await state.client.disconnect()
        self._login_state.pop(state.telegram_user_id)
        self._logger.error(
            event=EventNames.USER_LOGIN_FAILED,
            user_id=state.user_id,
            telegram_user_id=state.telegram_user_id,
            reason=reason,
        )

    async def _cleanup_pending(self, telegram_user_id: int) -> None:
        state = self._login_state.pop(telegram_user_id)
        if state is not None and state.client.is_connected:
            await state.client.disconnect()

    async def _get_active_user_session(self, user_id: int) -> Session | None:
        async with self._uow_factory() as uow:
            sessions = await uow.sessions.list_by_owner(
                SessionOwnerType.USER,
                user_id,
                status=SessionStatus.ACTIVE,
            )
        return sessions[0] if sessions else None
