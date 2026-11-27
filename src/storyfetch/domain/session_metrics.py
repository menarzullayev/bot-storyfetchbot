"""Session metrics — separate from Session aggregate (STORY-84, ADR-034)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(slots=True)
class SessionMetrics:
    """Health and usage metrics for session selection — not on Session row."""

    id: int | None
    session_id: int
    health_score: float
    success_rate: float
    error_count: int
    flood_wait_until: datetime | None
    last_used_at: datetime | None
    cooldown_until: datetime | None
    created_at: datetime
    updated_at: datetime

    def record_success(self) -> None:
        self.error_count = max(0, self.error_count - 1)
        self.success_rate = min(1.0, self.success_rate + 0.05)
        self.health_score = min(100.0, self.health_score + 2.0)
        self.last_used_at = datetime.now(UTC)
        self._touch()

    def record_failure(self, *, flood_wait_until: datetime | None = None) -> None:
        self.error_count += 1
        self.success_rate = max(0.0, self.success_rate - 0.1)
        self.health_score = max(0.0, self.health_score - 10.0)
        if flood_wait_until is not None:
            self.flood_wait_until = flood_wait_until
        self.last_used_at = datetime.now(UTC)
        self._touch()

    def enter_cooldown(self, until: datetime) -> None:
        self.cooldown_until = until
        self._touch()

    def clear_cooldown(self) -> None:
        self.cooldown_until = None
        self._touch()

    def is_available(self, *, now: datetime | None = None) -> bool:
        current = now or datetime.now(UTC)
        if self.cooldown_until is not None and self.cooldown_until > current:
            return False
        if self.flood_wait_until is not None and self.flood_wait_until > current:
            return False
        return True

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
