"""Job aggregate — durable queue work units (STORY-14, ADR-040..042).

Rules:
- Jobs are durable (DB-backed), survive worker crashes (ADR-040).
- Payload is opaque JSON — Job does not interpret structure (ADR-041).
- No execution results stored on Job (ADR-042).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class JobQueue(StrEnum):
    MEDIA_FREE = "media_free"
    MEDIA_PREMIUM = "media_premium"
    WATCH_CHECK = "watch_check"
    WATCH_NOTIFY = "watch_notify"
    ADMIN_TASKS = "admin_tasks"
    MAINTENANCE = "maintenance"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DEAD_LETTER = "dead_letter"


class JobStatusTransitionError(ValueError):
    """Raised when a job lifecycle transition is not allowed."""


@dataclass(slots=True)
class Job:
    """Managed job — routing, opaque payload, execution state."""

    id: int | None
    queue: JobQueue
    type: str
    payload: dict[str, Any]
    status: JobStatus
    attempts: int
    max_attempts: int
    scheduled_at: datetime | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime

    def schedule(self, scheduled_at: datetime) -> None:
        self._ensure_pending_like()
        self.scheduled_at = scheduled_at
        self.status = JobStatus.PENDING
        self._touch()

    def start(self) -> None:
        self._ensure_runnable()
        self.attempts += 1
        self.status = JobStatus.RUNNING
        now = datetime.now(UTC)
        self.started_at = now
        self.finished_at = None
        self._touch()

    def complete(self) -> None:
        if self.status != JobStatus.RUNNING:
            msg = f"Cannot complete job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)
        self.status = JobStatus.COMPLETED
        self.finished_at = datetime.now(UTC)
        self._touch()

    def cancel(self) -> None:
        if self.status in (JobStatus.COMPLETED, JobStatus.DEAD_LETTER):
            msg = f"Cannot cancel job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)
        self.status = JobStatus.CANCELLED
        self.finished_at = datetime.now(UTC)
        self._touch()

    def record_failure(self, *, retry_at: datetime | None = None) -> None:
        """Mark failure; retry to pending, dead-letter, or terminal failed."""
        if self.status != JobStatus.RUNNING:
            msg = f"Cannot fail job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)
        if self.attempts >= self.max_attempts:
            self.status = JobStatus.DEAD_LETTER
            self.finished_at = datetime.now(UTC)
        elif retry_at is not None:
            self.status = JobStatus.PENDING
            self.scheduled_at = retry_at
            self.started_at = None
        else:
            self.status = JobStatus.FAILED
            self.finished_at = datetime.now(UTC)
        self._touch()

    def move_to_dead_letter(self) -> None:
        if self.status in (JobStatus.COMPLETED, JobStatus.CANCELLED):
            msg = f"Cannot dead-letter job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)
        self.status = JobStatus.DEAD_LETTER
        self.finished_at = datetime.now(UTC)
        self._touch()

    def _ensure_pending_like(self) -> None:
        if self.status not in (JobStatus.PENDING, JobStatus.FAILED):
            msg = f"Cannot reschedule job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)

    def _ensure_runnable(self) -> None:
        if self.status not in (JobStatus.PENDING, JobStatus.FAILED):
            msg = f"Cannot start job while status is {self.status.value}"
            raise JobStatusTransitionError(msg)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
