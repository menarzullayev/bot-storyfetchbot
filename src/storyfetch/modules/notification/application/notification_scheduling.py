"""Notification scheduling service (STORY-117, EPIC-13)."""

from __future__ import annotations

from collections.abc import Callable

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import JobQueue
from storyfetch.modules.notification.application.contracts.types import NotificationType
from storyfetch.modules.notification.application.delivery_tracking import DeliveryTracking
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class NotificationSchedulingService:
    """Schedules and processes watch notification jobs."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        queue_service: JobQueueService,
        delivery_tracking: DeliveryTracking,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._queue_service = queue_service
        self._delivery_tracking = delivery_tracking
        self._logger = logger or get_logger("storyfetch.modules.watch.application.notifications")

    async def schedule_notifications(
        self,
        watch_ids: list[int],
        story_id: int,
    ) -> list[int]:
        job_ids: list[int] = []
        for watch_id in watch_ids:
            async with self._uow_factory() as uow:
                watch = await uow.watches.get_by_id(watch_id)
                if watch is None:
                    msg = f"Watch {watch_id} not found"
                    raise LookupError(msg)
                target_id = watch.target_id
                user_id = watch.user_id

            notification = await self._delivery_tracking.create_pending(
                user_id=user_id,
                notification_type=NotificationType.WATCH_STORY,
                payload={
                    "watch_id": watch_id,
                    "story_id": story_id,
                    "target_id": target_id,
                },
            )
            job = await self._queue_service.enqueue(
                JobQueue.WATCH_NOTIFY,
                "deliver_notification",
                {
                    "notification_id": notification.id,
                    "watch_id": watch_id,
                    "story_id": story_id,
                },
            )
            if job.id is not None:
                job_ids.append(job.id)
            self._logger.info(
                event=EventNames.NOTIFICATION_SCHEDULED,
                watch_id=watch_id,
                story_id=story_id,
                job_id=job.id,
                notification_id=notification.id,
            )
        return job_ids

    async def deliver_notification(self, watch_id: int, story_id: int) -> None:
        """Legacy entry point — updates watch delivery without Telegram send."""
        async with self._uow_factory() as uow:
            watch = await uow.watches.get_by_id(watch_id)
            if watch is None:
                msg = f"Watch {watch_id} not found"
                raise LookupError(msg)
            watch.update_delivery(story_id)
            await uow.watches.save(watch)
            await uow.commit()
