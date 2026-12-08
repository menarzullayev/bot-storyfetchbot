"""Session registry service (STORY-80)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.modules.session.infrastructure.capabilities import DEFAULT_SESSION_CAPABILITIES
from storyfetch.shared.db.uow import UnitOfWork


class SessionRegistryService:
    """Lists and registers sessions with metrics bootstrap."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def list_active(
        self,
        *,
        owner_type: SessionOwnerType | None = None,
        owner_id: int | None = None,
    ) -> list[Session]:
        async with self._uow_factory() as uow:
            if owner_type is not None:
                return await uow.sessions.list_by_owner(
                    owner_type,
                    owner_id,
                    status=SessionStatus.ACTIVE,
                )
            return await uow.sessions.list_by_status(SessionStatus.ACTIVE)

    async def ensure_metrics(self, session_id: int) -> SessionMetrics:
        now = datetime.now(UTC)
        async with self._uow_factory() as uow:
            existing = await uow.session_metrics.get_by_session_id(session_id)
            if existing is not None:
                return existing
            metrics = SessionMetrics(
                id=None,
                session_id=session_id,
                health_score=50.0,
                success_rate=1.0,
                error_count=0,
                flood_wait_until=None,
                last_used_at=None,
                cooldown_until=None,
                created_at=now,
                updated_at=now,
            )
            created = await uow.session_metrics.add(metrics)
            await uow.commit()
            return created

    async def list_by_risk_tier(self, tier: SessionRiskTier) -> list[Session]:
        async with self._uow_factory() as uow:
            sessions = await uow.sessions.list_by_risk_tier(tier)
            return [s for s in sessions if s.status == SessionStatus.ACTIVE]

    def default_capabilities(self) -> list[str]:
        return list(DEFAULT_SESSION_CAPABILITIES)
