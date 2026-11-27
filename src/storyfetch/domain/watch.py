"""Watch aggregate — User ↔ Target relationship + delivery state (STORY-13, ADR-037..039).

Rules:
- Target owns polling state; Watch owns delivery state (``last_notified_story_id``).
- UNIQUE ``(user_id, target_id)`` — one watch per user per target.
- No polling metrics on Watch (activity_score, watcher_count, poll_count).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class WatchStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"
    DELETED = "deleted"


class WatchStatusTransitionError(ValueError):
    """Raised when a lifecycle transition is not allowed."""


@dataclass(slots=True)
class Watch:
    """Managed watch — who watches whom and how far notifications were delivered."""

    id: int | None
    user_id: int
    target_id: int
    last_notified_story_id: int | None
    status: WatchStatus
    created_at: datetime
    updated_at: datetime

    def pause(self) -> None:
        self._ensure_not_deleted()
        if self.status == WatchStatus.DISABLED:
            msg = "Disabled watches cannot be paused"
            raise WatchStatusTransitionError(msg)
        self.status = WatchStatus.PAUSED
        self._touch()

    def activate(self) -> None:
        self._ensure_not_deleted()
        if self.status == WatchStatus.DISABLED:
            msg = "Disabled watches cannot be activated"
            raise WatchStatusTransitionError(msg)
        self.status = WatchStatus.ACTIVE
        self._touch()

    def disable(self) -> None:
        self._ensure_not_deleted()
        self.status = WatchStatus.DISABLED
        self._touch()

    def delete(self) -> None:
        self.status = WatchStatus.DELETED
        self._touch()

    def update_delivery(self, last_notified_story_id: int) -> None:
        """Record the latest story id delivered to this watcher."""
        self._ensure_deliverable()
        self.last_notified_story_id = last_notified_story_id
        self._touch()

    def _ensure_not_deleted(self) -> None:
        if self.status == WatchStatus.DELETED:
            msg = "Watch is deleted"
            raise WatchStatusTransitionError(msg)

    def _ensure_deliverable(self) -> None:
        if self.status != WatchStatus.ACTIVE:
            msg = f"Cannot update delivery while status is {self.status.value}"
            raise WatchStatusTransitionError(msg)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
