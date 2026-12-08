"""Base worker — claim/process/complete lifecycle."""

from __future__ import annotations

import asyncio
import contextlib
from abc import ABC, abstractmethod
from collections.abc import Callable

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class BaseWorker(ABC):
    """Polls a single queue and processes jobs."""

    def __init__(
        self,
        queue: JobQueue,
        queue_service: JobQueueService,
        *,
        poll_interval_seconds: float = 1.0,
        batch_size: int = 10,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._queue = queue
        self._queue_service = queue_service
        self._poll_interval = poll_interval_seconds
        self._batch_size = batch_size
        self._logger = logger or get_logger(f"storyfetch.runtime.workers.{queue.value}")
        self._running = False
        self._task: asyncio.Task[None] | None = None

    @property
    def queue(self) -> JobQueue:
        return self._queue

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._logger.info(event=EventNames.WORKER_STARTED, queue=self._queue.value)
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        self._logger.info(event=EventNames.WORKER_STOPPED, queue=self._queue.value)

    async def process_once(self) -> int:
        jobs = await self._queue_service.claim_next(self._queue, limit=self._batch_size)
        for job in jobs:
            await self._process_job(job)
        return len(jobs)

    async def _run_loop(self) -> None:
        while self._running:
            self._logger.debug(event=EventNames.WORKER_TICK, queue=self._queue.value)
            await self.process_once()
            await asyncio.sleep(self._poll_interval)

    async def _process_job(self, job: Job) -> None:
        try:
            await self.handle(job)
            await self._queue_service.complete(job)
        except Exception as exc:
            await self._queue_service.fail(job, error=str(exc))

    @abstractmethod
    async def handle(self, job: Job) -> None: ...


WorkerHandler = Callable[[Job], asyncio.Future[None] | None]
