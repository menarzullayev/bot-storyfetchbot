"""Settings → Sessions UI aggregate — list/detail/remove for the current Telegram user."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from storyfetch.modules.session.domain.session import (
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.infrastructure.exceptions import (
    SessionAccessDeniedError,
    SessionNotFoundError,
)
from storyfetch.modules.session.infrastructure.manager import SessionStorageManager
from storyfetch.shared.db.uow import UnitOfWork


@dataclass(frozen=True, slots=True)
class SessionListItem:
    session_id: int
    risk_tier: SessionRiskTier
    status: SessionStatus
    created_at: datetime
    health_score: float | None


@dataclass(frozen=True, slots=True)
class SessionDetail:
    session_id: int
    risk_tier: SessionRiskTier
    status: SessionStatus
    capabilities: list[str]
    created_at: datetime
    updated_at: datetime
    health_score: float | None
    success_rate: float | None
    last_used_at: datetime | None
    cooldown_until: datetime | None


class SessionsScreenService:
    """Read/write aggregate for the Settings → Sessions bot screen.

    Separate from ``SessionRegistryService`` (scheduler-facing infra, bootstraps
    metrics as a side effect) — this is a pure UI read path plus an ownership-checked
    delete, so it never mutates state the scheduler depends on.
    """

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        session_storage: SessionStorageManager,
    ) -> None:
        self._uow_factory = uow_factory
        self._session_storage = session_storage

    async def list_for_user(self, *, telegram_user_id: int) -> list[SessionListItem]:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
            if user is None:
                return []
            sessions = await uow.sessions.list_by_owner(SessionOwnerType.USER, user.id)
            items: list[SessionListItem] = []
            for session in sessions:
                if session.status == SessionStatus.DELETED or session.id is None:
                    continue
                metrics = await uow.session_metrics.get_by_session_id(session.id)
                items.append(
                    SessionListItem(
                        session_id=session.id,
                        risk_tier=session.risk_tier,
                        status=session.status,
                        created_at=session.created_at,
                        health_score=metrics.health_score if metrics else None,
                    )
                )
            return items

    async def get_detail(
        self,
        *,
        telegram_user_id: int,
        session_id: int,
    ) -> SessionDetail | None:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
            if user is None:
                return None
            session = await uow.sessions.get_by_id(session_id)
            if (
                session is None
                or session.owner_type != SessionOwnerType.USER
                or session.owner_id != user.id
                or session.status == SessionStatus.DELETED
            ):
                return None
            metrics = await uow.session_metrics.get_by_session_id(session_id)
            return SessionDetail(
                session_id=session_id,
                risk_tier=session.risk_tier,
                status=session.status,
                capabilities=list(session.capabilities),
                created_at=session.created_at,
                updated_at=session.updated_at,
                health_score=metrics.health_score if metrics else None,
                success_rate=metrics.success_rate if metrics else None,
                last_used_at=metrics.last_used_at if metrics else None,
                cooldown_until=metrics.cooldown_until if metrics else None,
            )

    async def remove(self, *, telegram_user_id: int, session_id: int) -> bool:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
        if user is None:
            return False
        try:
            await self._session_storage.delete(session_id, owner_user_id=user.id)
        except SessionNotFoundError, SessionAccessDeniedError:
            return False
        return True
