"""SQLAlchemy SessionMetricsRepository."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.modules.session.infrastructure.models.session_metrics import SessionMetricsModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)


def session_metrics_to_domain(row: SessionMetricsModel) -> SessionMetrics:
    return SessionMetrics(
        id=row.id,
        session_id=row.session_id,
        health_score=row.health_score,
        success_rate=row.success_rate,
        error_count=row.error_count,
        flood_wait_until=row.flood_wait_until,
        last_used_at=row.last_used_at,
        cooldown_until=row.cooldown_until,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def session_metrics_to_model(metrics: SessionMetrics) -> SessionMetricsModel:
    return SessionMetricsModel(
        session_id=metrics.session_id,
        health_score=metrics.health_score,
        success_rate=metrics.success_rate,
        error_count=metrics.error_count,
        flood_wait_until=metrics.flood_wait_until,
        last_used_at=metrics.last_used_at,
        cooldown_until=metrics.cooldown_until,
        created_at=metrics.created_at,
        updated_at=metrics.updated_at,
    )


def apply_session_metrics_to_model(metrics: SessionMetrics, row: SessionMetricsModel) -> None:
    row.health_score = metrics.health_score
    row.success_rate = metrics.success_rate
    row.error_count = metrics.error_count
    row.flood_wait_until = metrics.flood_wait_until
    row.last_used_at = metrics.last_used_at
    row.cooldown_until = metrics.cooldown_until
    row.updated_at = metrics.updated_at


class SQLAlchemySessionMetricsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_session_id(self, session_id: int) -> SessionMetrics | None:
        result = await self._session.execute(
            select(SessionMetricsModel).where(SessionMetricsModel.session_id == session_id)
        )
        row = result.scalar_one_or_none()
        return session_metrics_to_domain(row) if row is not None else None

    async def list_available(self) -> list[SessionMetrics]:
        now = datetime.now(UTC)
        result = await self._session.execute(select(SessionMetricsModel))
        rows = result.scalars().all()
        metrics = [session_metrics_to_domain(row) for row in rows]
        return [m for m in metrics if m.is_available(now=now)]

    async def add(self, metrics: SessionMetrics) -> SessionMetrics:
        require_new_entity(metrics.id, "session_metrics")
        row = await flush_new(self._session, session_metrics_to_model(metrics))
        await self._session.refresh(row)
        return session_metrics_to_domain(row)

    async def save(self, metrics: SessionMetrics) -> SessionMetrics:
        entity_id = require_existing_entity(metrics.id, "session_metrics")
        row = await require_row(self._session, SessionMetricsModel, entity_id)
        apply_session_metrics_to_model(metrics, row)
        await self._session.flush()
        await self._session.refresh(row)
        return session_metrics_to_domain(row)
