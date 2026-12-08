"""Notification aggregate — delivery tracking only (STORY-18, ADR-050).

Rules:
- Notification stores delivery state only — it does not send messages (ADR-050).
- ``payload`` is opaque JSON for downstream delivery workers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class NotificationStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


class NotificationStatusTransitionError(ValueError):
    """Raised when a notification lifecycle transition is not allowed."""


@dataclass(slots=True)
class Notification:
    """Tracked notification — type, payload, delivery state."""

    id: int | None
    user_id: int
    type: str
    payload: dict[str, Any]
    status: NotificationStatus
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime

    def mark_sent(self, *, sent_at: datetime | None = None) -> None:
        if self.status != NotificationStatus.PENDING:
            msg = f"Cannot mark sent while status is {self.status.value}"
            raise NotificationStatusTransitionError(msg)
        self.status = NotificationStatus.SENT
        self.sent_at = sent_at or datetime.now(UTC)
        self._touch()

    def mark_failed(self) -> None:
        if self.status != NotificationStatus.PENDING:
            msg = f"Cannot mark failed while status is {self.status.value}"
            raise NotificationStatusTransitionError(msg)
        self.status = NotificationStatus.FAILED
        self._touch()

    def cancel(self) -> None:
        if self.status != NotificationStatus.PENDING:
            msg = f"Cannot cancel while status is {self.status.value}"
            raise NotificationStatusTransitionError(msg)
        self.status = NotificationStatus.CANCELLED
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
