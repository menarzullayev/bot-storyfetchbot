"""Session restore service — load encrypted sessions on startup (STORY-26)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.session.domain.session import Session, SessionStatus
from storyfetch.modules.session.infrastructure.manager import SessionStorageManager
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import EventNames, StructuredLogger, get_logger


@dataclass(frozen=True, slots=True)
class RestoreItemResult:
    session_id: int
    success: bool
    reason: str | None = None


@dataclass(slots=True)
class RestoreBatchResult:
    restored: list[RestoreItemResult] = field(default_factory=list)

    @property
    def success_count(self) -> int:
        return sum(1 for item in self.restored if item.success)

    @property
    def failure_count(self) -> int:
        return sum(1 for item in self.restored if not item.success)


class SessionRestoreService:
    """Decrypt sessions, connect clients, validate — failures isolated per session."""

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
            "storyfetch.modules.session.application.session_restore"
        )

    async def restore_all_active(self, *, limit: int = 100) -> RestoreBatchResult:
        self._logger.info(event=EventNames.SESSION_RESTORE_STARTED)
        async with self._uow_factory() as uow:
            sessions = await uow.sessions.list_by_status(SessionStatus.ACTIVE, limit=limit)

        batch = RestoreBatchResult()
        for session in sessions:
            if session.id is None:
                continue
            item = await self.restore_one(session.id)
            batch.restored.append(item)

        self._logger.info(
            event=EventNames.SESSION_RESTORE_COMPLETED,
            success_count=batch.success_count,
            failure_count=batch.failure_count,
        )
        return batch

    async def restore_one(self, session_id: int) -> RestoreItemResult:
        try:
            session, raw = await self._session_storage.load(session_id)
            self._userbot_manager.create_client(
                session_id=session_id,
                session_string=raw,
            )
            await self._userbot_manager.connect(session_id)
            validation = await self._userbot_manager.validate(session_id)
            if not validation.valid:
                await self._mark_invalid(session)
                await self._userbot_manager.disconnect(session_id)
                self._logger.error(
                    event=EventNames.SESSION_RESTORE_FAILED,
                    session_id=session_id,
                    reason=validation.reason,
                )
                return RestoreItemResult(
                    session_id=session_id,
                    success=False,
                    reason=str(validation.reason),
                )
        except Exception as exc:
            await self._mark_invalid_by_id(session_id)
            self._logger.error(
                event=EventNames.SESSION_RESTORE_FAILED,
                session_id=session_id,
                reason=str(exc),
            )
            return RestoreItemResult(session_id=session_id, success=False, reason=str(exc))

        self._logger.info(event=EventNames.SESSION_RESTORE_COMPLETED, session_id=session_id)
        return RestoreItemResult(session_id=session_id, success=True)

    async def _mark_invalid(self, session: Session) -> None:
        session.invalidate()
        async with self._uow_factory() as uow:
            await uow.sessions.save(session)
            await uow.commit()

    async def _mark_invalid_by_id(self, session_id: int) -> None:
        async with self._uow_factory() as uow:
            session = await uow.sessions.get_by_id(session_id)
            if session is None:
                return
            session.invalidate()
            await uow.sessions.save(session)
            await uow.commit()
