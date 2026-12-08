"""Session scheduler service (STORY-85, ADR-011)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from storyfetch.modules.session.application.session_registry import SessionRegistryService
from storyfetch.modules.session.domain.session import Session, SessionStatus
from storyfetch.modules.session.infrastructure.cooldown import CooldownManager
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.domain.ids import require_id


class SessionSchedulerService:
    """Reactivates sessions after cooldown expires."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        registry: SessionRegistryService,
        cooldown_manager: CooldownManager,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._registry = registry
        self._cooldown_manager = cooldown_manager

    async def process_expired_cooldowns(self) -> list[Session]:
        del self._settings
        now = datetime.now(UTC)
        reactivated: list[Session] = []
        async with self._uow_factory() as uow:
            sessions = await uow.sessions.list_by_status(SessionStatus.COOLDOWN)
            for session in sessions:
                metrics = await uow.session_metrics.get_by_session_id(
                    require_id(session.id, "session")
                )
                if metrics is None:
                    continue
                if metrics.cooldown_until is not None and metrics.cooldown_until <= now:
                    session.activate()
                    metrics.clear_cooldown()
                    saved = await uow.sessions.save(session)
                    await uow.session_metrics.save(metrics)
                    reactivated.append(saved)
            if reactivated:
                await uow.commit()
        return reactivated

    async def schedule_maintenance(self) -> datetime:
        return datetime.now(UTC) + timedelta(minutes=5)
