"""Admin worker — admin.tasks queue (STORY-75)."""

from __future__ import annotations

from storyfetch.core.logging import StructuredLogger, get_logger
from storyfetch.core.logging.events import EventNames
from storyfetch.domain.job import Job, JobQueue
from storyfetch.queue.service import JobQueueService
from storyfetch.workers.base import BaseWorker


class AdminWorker(BaseWorker):
    """Processes admin task jobs — placeholder handlers for admin operations."""

    def __init__(
        self,
        queue_service: JobQueueService,
        logger: StructuredLogger | None = None,
        *,
        poll_interval_seconds: float = 5.0,
    ) -> None:
        super().__init__(
            JobQueue.ADMIN_TASKS,
            queue_service,
            poll_interval_seconds=poll_interval_seconds,
            logger=logger or get_logger("storyfetch.workers.admin"),
        )

    async def handle(self, job: Job) -> None:
        task_type = job.payload.get("task_type", "noop")
        self._logger.info(event=EventNames.JOB_FINISHED, task_type=task_type, job_id=job.id)
