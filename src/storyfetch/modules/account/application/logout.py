"""Logout service — disconnect client and mark session deleted (STORY-25)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.session.domain.session import Session, SessionOwnerType, SessionStatus
from storyfetch.modules.session.infrastructure.manager import SessionStorageManager
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import EventNames, StructuredLogger, get_logger


@dataclass(frozen=True, slots=True)
class LogoutResult:
    success: bool
    session_id: int | None = None
    message_key: str = "logout-success"


class LogoutService:
    """Disconnect userbot client and soft-delete encrypted session."""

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
        self._logger = logger or get_logger("storyfetch.modules.account.application.logout")

    async def logout_user(self, *, user_id: int) -> LogoutResult:
        self._logger.info(event=EventNames.USER_LOGOUT_STARTED, user_id=user_id)

        session = await self._get_active_session(user_id)
        if session is None or session.id is None:
            self._logger.info(event=EventNames.USER_LOGOUT_COMPLETED, user_id=user_id, found=False)
            return LogoutResult(success=False, message_key="logout-no-session")

        await self._userbot_manager.disconnect(session.id)
        self._userbot_manager.remove_client(session.id)
        deleted = await self._session_storage.delete(session.id, owner_user_id=user_id)

        self._logger.info(
            event=EventNames.USER_LOGOUT_COMPLETED,
            user_id=user_id,
            session_id=deleted.id,
        )
        return LogoutResult(success=True, session_id=deleted.id)

    async def _get_active_session(self, user_id: int) -> Session | None:
        async with self._uow_factory() as uow:
            sessions = await uow.sessions.list_by_owner(
                SessionOwnerType.USER,
                user_id,
                status=SessionStatus.ACTIVE,
            )
        return sessions[0] if sessions else None
