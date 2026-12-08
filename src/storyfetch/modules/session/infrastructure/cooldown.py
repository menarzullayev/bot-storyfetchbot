"""Cooldown manager — session cooldown enforcement (STORY-87)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from storyfetch.modules.session.domain.session import Session
from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.shared.db.uow import UnitOfWork


class CooldownManager:
    """Manages session cooldown state via metrics + session status."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        *,
        default_cooldown_seconds: int = 60,
    ) -> None:
        self._uow_factory = uow_factory
        self._default_cooldown = timedelta(seconds=default_cooldown_seconds)

    async def enter_cooldown(
        self,
        session: Session,
        metrics: SessionMetrics,
        *,
        duration: timedelta | None = None,
    ) -> tuple[Session, SessionMetrics]:
        until = datetime.now(UTC) + (duration or self._default_cooldown)
        session.enter_cooldown()
        metrics.enter_cooldown(until)
        async with self._uow_factory() as uow:
            saved_session = await uow.sessions.save(session)
            saved_metrics = await uow.session_metrics.save(metrics)
            await uow.commit()
        return saved_session, saved_metrics

    async def clear_cooldown(
        self,
        session: Session,
        metrics: SessionMetrics,
    ) -> tuple[Session, SessionMetrics]:
        session.activate()
        metrics.clear_cooldown()
        async with self._uow_factory() as uow:
            saved_session = await uow.sessions.save(session)
            saved_metrics = await uow.session_metrics.save(metrics)
            await uow.commit()
        return saved_session, saved_metrics

    def is_in_cooldown(self, metrics: SessionMetrics, *, now: datetime | None = None) -> bool:
        current = now or datetime.now(UTC)
        return metrics.cooldown_until is not None and metrics.cooldown_until > current
