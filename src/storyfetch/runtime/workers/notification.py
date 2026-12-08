"""Notification worker — WATCH_NOTIFY queue (EPIC-13)."""

from __future__ import annotations

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus
from storyfetch.modules.notification.application.delivery_retry import DeliveryRetryService
from storyfetch.modules.notification.application.delivery_tracking import DeliveryTracking
from storyfetch.modules.notification.application.notification_dispatcher import (
    NotificationDispatcher,
)
from storyfetch.runtime.workers.base import BaseWorker


class NotificationWorker(BaseWorker):
    """Processes watch notification delivery jobs."""

    def __init__(
        self,
        queue_service: JobQueueService,
        dispatcher: NotificationDispatcher,
        delivery_tracking: DeliveryTracking,
        delivery_retry: DeliveryRetryService,
        *,
        poll_interval_seconds: float = 2.0,
    ) -> None:
        super().__init__(
            JobQueue.WATCH_NOTIFY,
            queue_service,
            poll_interval_seconds=poll_interval_seconds,
        )
        self._dispatcher = dispatcher
        self._delivery_tracking = delivery_tracking
        self._delivery_retry = delivery_retry

    async def handle(self, job: Job) -> None:
        notification_id = job.payload.get("notification_id")
        if notification_id is None:
            msg = "watch_notify job requires notification_id"
            raise ValueError(msg)
        await self._dispatcher.dispatch(int(notification_id))

    async def _process_job(self, job: Job) -> None:
        try:
            await self.handle(job)
            await self._queue_service.complete(job)
        except Exception as exc:
            saved = await self._queue_service.fail(job, error=str(exc))
            if saved.status == JobStatus.DEAD_LETTER:
                notification_id = job.payload.get("notification_id")
                if notification_id is not None:
                    await self._delivery_tracking.mark_failed(int(notification_id))
