"""Target aggregate — canonical watchable entity (STORY-12, ADR-035/036).

Frozen aggregate — who we watch, not who is watching (Watch is STORY-13).

Rules:
- Canonical identity: ``(entity_type, telegram_user_id)`` UNIQUE.
- ``username`` / ``title`` are informational snapshots — not indexed.
- Polling state: ``last_story_id``, ``last_story_date``, ``last_check_at``.
- No metrics: watcher_count, activity_score, poll_count, download_count.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class TargetEntityType(StrEnum):
    TELEGRAM_USER = "telegram_user"
    TELEGRAM_CHANNEL = "telegram_channel"
    TELEGRAM_CHAT = "telegram_chat"


class TargetStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"
    DELETED = "deleted"


class TargetStatusTransitionError(ValueError):
    """Raised when a lifecycle transition is not allowed."""


@dataclass(slots=True)
class Target:
    """Canonical target — watch engine identity + polling cursor."""

    id: int | None
    entity_type: TargetEntityType
    telegram_user_id: int
    username: str | None
    title: str | None
    last_story_id: int | None
    last_story_date: datetime | None
    last_check_at: datetime | None
    status: TargetStatus
    created_at: datetime
    updated_at: datetime

    def disable(self) -> None:
        self._ensure_not_deleted()
        self.status = TargetStatus.DISABLED
        self._touch()

    def activate(self) -> None:
        self._ensure_not_deleted()
        self.status = TargetStatus.ACTIVE
        self._touch()

    def delete(self) -> None:
        self.status = TargetStatus.DELETED
        self._touch()

    def update_snapshot(
        self,
        *,
        username: str | None = None,
        title: str | None = None,
    ) -> None:
        self._ensure_not_deleted()
        if username is not None:
            self.username = username
        if title is not None:
            self.title = title
        self._touch()

    def update_polling_state(
        self,
        *,
        last_story_id: int | None = None,
        last_story_date: datetime | None = None,
        last_check_at: datetime | None = None,
    ) -> None:
        self._ensure_pollable()
        if last_story_id is not None:
            self.last_story_id = last_story_id
        if last_story_date is not None:
            self.last_story_date = last_story_date
        if last_check_at is not None:
            self.last_check_at = last_check_at
        self._touch()

    def _ensure_not_deleted(self) -> None:
        if self.status == TargetStatus.DELETED:
            msg = "Target is deleted"
            raise TargetStatusTransitionError(msg)

    def _ensure_pollable(self) -> None:
        if self.status != TargetStatus.ACTIVE:
            msg = f"Target is not pollable while status is {self.status.value}"
            raise TargetStatusTransitionError(msg)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
