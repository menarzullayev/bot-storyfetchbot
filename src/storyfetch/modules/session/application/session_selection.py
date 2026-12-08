"""Session selection service + multi-factor scoring (STORY-86, ADR-012)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import ClassVar

from storyfetch.modules.session.application.session_registry import SessionRegistryService
from storyfetch.modules.session.domain.session import Session, SessionRiskTier, SessionStatus
from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability, has_capability
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.domain.ids import require_id
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


@dataclass(frozen=True, slots=True)
class ScoredSession:
    session: Session
    metrics: SessionMetrics
    score: float


class SessionSelector:
    """Multi-factor session scoring — health, success rate, risk tier, cooldown."""

    RISK_WEIGHTS: ClassVar[dict[SessionRiskTier, float]] = {
        SessionRiskTier.TRUSTED: 20.0,
        SessionRiskTier.NORMAL: 10.0,
        SessionRiskTier.QUARANTINE: -50.0,
    }

    def score(
        self,
        session: Session,
        metrics: SessionMetrics,
        *,
        now: datetime | None = None,
    ) -> float:
        current = now or datetime.now(UTC)
        if session.status != SessionStatus.ACTIVE:
            return -1000.0
        if not metrics.is_available(now=current):
            return -500.0
        base = metrics.health_score + metrics.success_rate * 50.0
        base += self.RISK_WEIGHTS.get(session.risk_tier, 0.0)
        base -= metrics.error_count * 5.0
        if metrics.last_used_at is not None:
            idle_seconds = (current - metrics.last_used_at).total_seconds()
            base += min(idle_seconds / 60.0, 10.0)
        return base

    def select_best(
        self,
        candidates: list[tuple[Session, SessionMetrics]],
        *,
        required_capability: SessionCapability | None = None,
        now: datetime | None = None,
    ) -> ScoredSession | None:
        scored: list[ScoredSession] = []
        for session, metrics in candidates:
            if required_capability is not None and not has_capability(
                session.capabilities,
                required_capability,
            ):
                continue
            score = self.score(session, metrics, now=now)
            if score > -500.0:
                scored.append(ScoredSession(session=session, metrics=metrics, score=score))
        if not scored:
            return None
        return max(scored, key=lambda item: item.score)


class SessionSelectionService:
    """Selects optimal session for a given capability."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        registry: SessionRegistryService,
        selector: SessionSelector | None = None,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._registry = registry
        self._selector = selector or SessionSelector()
        self._logger = logger or get_logger("storyfetch.modules.session.infrastructure.selection")

    async def select_for_capability(
        self,
        capability: SessionCapability,
        *,
        owner_user_id: int | None = None,
    ) -> ScoredSession | None:
        async with self._uow_factory() as uow:
            if owner_user_id is not None:
                from storyfetch.modules.session.domain.session import SessionOwnerType

                sessions = await uow.sessions.list_by_owner(
                    SessionOwnerType.USER,
                    owner_user_id,
                    status=SessionStatus.ACTIVE,
                )
            else:
                sessions = await uow.sessions.list_by_status(SessionStatus.ACTIVE)
            candidates: list[tuple[Session, SessionMetrics]] = []
            for session in sessions:
                metrics = await uow.session_metrics.get_by_session_id(
                    require_id(session.id, "session")
                )
                if metrics is None:
                    metrics = await self._registry.ensure_metrics(require_id(session.id, "session"))
                candidates.append((session, metrics))
        result = self._selector.select_best(
            candidates,
            required_capability=capability,
        )
        if result is not None:
            self._logger.info(
                event=EventNames.SESSION_SELECTED,
                session_id=result.session.id,
                score=result.score,
                capability=capability.value,
            )
        return result
