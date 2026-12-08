"""Storage cleanup worker — maintenance queue integration (STORY-62/63)."""

from __future__ import annotations

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue
from storyfetch.modules.storage.application.lifecycle import (
    CLEANUP_TASK_TYPES,
    STORAGE_CLEANUP_TASK,
    LifecycleManager,
)
from storyfetch.runtime.workers.base import BaseWorker
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class StorageCleanupWorker(BaseWorker):
    """Processes maintenance jobs for temp storage lifecycle."""

    def __init__(
        self,
        queue_service: JobQueueService,
        lifecycle_manager: LifecycleManager,
        logger: StructuredLogger | None = None,
        *,
        poll_interval_seconds: float = 30.0,
    ) -> None:
        super().__init__(
            JobQueue.MAINTENANCE,
            queue_service,
            poll_interval_seconds=poll_interval_seconds,
            logger=logger or get_logger("storyfetch.runtime.workers.storage_cleanup"),
        )
        self._lifecycle = lifecycle_manager

    async def start(self) -> None:
        await super().start()
        await self._lifecycle.ensure_scheduled()

    async def handle(self, job: Job) -> None:
        task_type = job.payload.get("task_type", STORAGE_CLEANUP_TASK)
        if task_type not in CLEANUP_TASK_TYPES:
            self._logger.info(event=EventNames.JOB_FINISHED, task_type=task_type, job_id=job.id)
            return
        await self._lifecycle.run_cycle()
        await self._lifecycle.schedule_next()
