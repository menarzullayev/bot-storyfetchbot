"""Delivery retry — notification job rescheduling (STORY-122)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from storyfetch.config.models import Settings
from storyfetch.db.uow import UnitOfWork
from storyfetch.domain.job import Job, JobQueue
from storyfetch.queue.retry import compute_retry_delay, next_retry_at
from storyfetch.queue.service import JobQueueService


class DeliveryRetryService:
    """Retry policy and re-enqueue for failed notification deliveries."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        queue_service: JobQueueService,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._queue_service = queue_service

    def should_retry(self, attempt: int, *, max_attempts: int | None = None) -> bool:
        limit = max_attempts if max_attempts is not None else self._settings.worker.max_job_retries
        return attempt < limit

    def retry_delay(self, attempt: int) -> datetime:
        return next_retry_at(attempt)

    def compute_delay_seconds(self, attempt: int) -> int:
        return int(compute_retry_delay(attempt).total_seconds())

    async def schedule_retry(
        self,
        *,
        notification_id: int,
        watch_id: int,
        story_id: int,
        attempt: int,
    ) -> Job:
        payload: dict[str, Any] = {
            "notification_id": notification_id,
            "watch_id": watch_id,
            "story_id": story_id,
        }
        return await self._queue_service.enqueue(
            JobQueue.WATCH_NOTIFY,
            "deliver_notification",
            payload,
            scheduled_at=self.retry_delay(attempt),
        )
