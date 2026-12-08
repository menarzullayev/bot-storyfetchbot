"""Session validation service — reusable by scheduler (STORY-27)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.account.infrastructure.userbot.validators import (
    ValidationFailureReason,
    ValidationResult,
    validate_domain_state,
    validate_telegram_client,
)
from storyfetch.modules.session.domain.session import Session, SessionOwnerType, SessionStatus
from storyfetch.modules.session.infrastructure.manager import SessionStorageManager
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import EventNames, StructuredLogger, get_logger


@dataclass(frozen=True, slots=True)
class SessionValidationReport:
    session_id: int
    result: ValidationResult


class SessionValidationService:
    """Validate session ownership state and Telegram authorization."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        session_storage: SessionStorageManager,
        userbot_manager: UserbotManager,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._session_storage = session_storage
        self._userbot_manager = userbot_manager
        self._logger = logger or get_logger(
            "storyfetch.modules.session.application.session_validation"
        )

    async def validate_session(self, session_id: int) -> SessionValidationReport:
        self._logger.info(event=EventNames.SESSION_VALIDATION_STARTED, session_id=session_id)

        async with self._uow_factory() as uow:
            session = await uow.sessions.get_by_id(session_id)
            if session is None:
                result = ValidationResult(
                    valid=False,
                    reason=ValidationFailureReason.SESSION_INVALID,
                )
                self._logger.error(
                    event=EventNames.SESSION_VALIDATION_FAILED,
                    session_id=session_id,
                    reason=result.reason,
                )
                return SessionValidationReport(session_id=session_id, result=result)

            user = None
            if session.owner_type == SessionOwnerType.USER and session.owner_id is not None:
                user = await uow.users.get_by_id(session.owner_id)

        domain_result = validate_domain_state(session, user)
        if domain_result is not None:
            self._logger.error(
                event=EventNames.SESSION_VALIDATION_FAILED,
                session_id=session_id,
                reason=domain_result.reason,
            )
            return SessionValidationReport(session_id=session_id, result=domain_result)

        client = self._userbot_manager.get_client(session_id)
        if client is None or not client.is_connected:
            try:
                _, raw = await self._session_storage.load(session_id)
                client = self._userbot_manager.create_client(
                    session_id=session_id,
                    session_string=raw,
                )
                await self._userbot_manager.connect(session_id)
            except Exception as exc:
                result = ValidationResult(
                    valid=False,
                    reason=ValidationFailureReason.TELEGRAM_ERROR,
                )
                await self._invalidate(session)
                self._logger.error(
                    event=EventNames.SESSION_VALIDATION_FAILED,
                    session_id=session_id,
                    reason=str(exc),
                )
                return SessionValidationReport(session_id=session_id, result=result)

        result = await validate_telegram_client(client)
        if not result.valid:
            await self._invalidate(session)
            self._logger.error(
                event=EventNames.SESSION_VALIDATION_FAILED,
                session_id=session_id,
                reason=result.reason,
            )
            return SessionValidationReport(session_id=session_id, result=result)

        self._logger.info(
            event=EventNames.SESSION_VALIDATION_COMPLETED,
            session_id=session_id,
            telegram_user_id=result.telegram_user_id,
        )
        return SessionValidationReport(session_id=session_id, result=result)

    async def _invalidate(self, session: Session) -> None:
        if session.status == SessionStatus.INVALID:
            return
        session.invalidate()
        async with self._uow_factory() as uow:
            await uow.sessions.save(session)
            await uow.commit()
