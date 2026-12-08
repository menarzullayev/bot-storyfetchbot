"""Watch worker — WATCH_CHECK queue only (STORY-73)."""

from __future__ import annotations

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue
from storyfetch.modules.watch.application.polling import PollingService
from storyfetch.runtime.workers.base import BaseWorker


class WatchWorker(BaseWorker):
    """Processes watch check jobs."""

    def __init__(
        self,
        queue_service: JobQueueService,
        polling_service: PollingService,
        *,
        poll_interval_seconds: float = 2.0,
    ) -> None:
        super().__init__(
            JobQueue.WATCH_CHECK,
            queue_service,
            poll_interval_seconds=poll_interval_seconds,
        )
        self._polling_service = polling_service

    async def handle(self, job: Job) -> None:
        target_id = job.payload.get("target_id")
        session_id = job.payload.get("session_id")
        if target_id is None or session_id is None:
            msg = "watch_check job requires target_id and session_id"
            raise ValueError(msg)
        await self._polling_service.check_target(int(target_id), int(session_id))
