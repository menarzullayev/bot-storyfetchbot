"""Session metrics repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.session.domain.session_metrics import SessionMetrics


class SessionMetricsRepository(Protocol):
    async def get_by_session_id(self, session_id: int) -> SessionMetrics | None: ...

    async def add(self, metrics: SessionMetrics) -> SessionMetrics: ...

    async def save(self, metrics: SessionMetrics) -> SessionMetrics: ...

    async def list_available(self) -> list[SessionMetrics]: ...
