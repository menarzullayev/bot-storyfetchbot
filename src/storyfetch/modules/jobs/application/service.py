"""Job queue service — durable DB-backed queue (STORY-70..78, ADR-040..042)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from storyfetch.modules.jobs.application.retry import next_retry_at
from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class JobQueueService:
    """Enqueue, claim, complete, fail jobs — all durable via DB."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        logger: StructuredLogger | None = None,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._logger = logger or get_logger("storyfetch.modules.jobs.application")

    async def enqueue(
        self,
        queue: JobQueue,
        job_type: str,
        payload: dict[str, Any],
        *,
        scheduled_at: datetime | None = None,
        max_attempts: int | None = None,
    ) -> Job:
        now = datetime.now(UTC)
        job = Job(
            id=None,
            queue=queue,
            type=job_type,
            payload=payload,
            status=JobStatus.PENDING,
            attempts=0,
            max_attempts=max_attempts or self._settings.worker.max_job_retries,
            scheduled_at=scheduled_at,
            started_at=None,
            finished_at=None,
            created_at=now,
            updated_at=now,
        )
        async with self._uow_factory() as uow:
            created = await uow.jobs.add(job)
            await uow.commit()
        self._logger.info(
            event=EventNames.JOB_CREATED,
            job_id=created.id,
            queue=queue.value,
            job_type=job_type,
        )
        return created

    async def claim_next(self, queue: JobQueue, *, limit: int = 1) -> list[Job]:
        now = datetime.now(UTC)
        claimed: list[Job] = []
        async with self._uow_factory() as uow:
            due = await uow.jobs.find_due_jobs(queue, before=now, limit=limit)
            for job in due:
                job.start()
                saved = await uow.jobs.save(job)
                claimed.append(saved)
                self._logger.info(
                    event=EventNames.JOB_STARTED,
                    job_id=saved.id,
                    queue=queue.value,
                    attempt=saved.attempts,
                )
            if claimed:
                await uow.commit()
        return claimed

    async def complete(self, job: Job) -> Job:
        job.complete()
        async with self._uow_factory() as uow:
            saved = await uow.jobs.save(job)
            await uow.commit()
        self._logger.info(event=EventNames.JOB_FINISHED, job_id=saved.id, queue=job.queue.value)
        return saved

    async def fail(self, job: Job, *, error: str | None = None) -> Job:
        retry_at = None
        if job.attempts < job.max_attempts:
            retry_at = next_retry_at(job.attempts)
        job.record_failure(retry_at=retry_at)
        async with self._uow_factory() as uow:
            saved = await uow.jobs.save(job)
            await uow.commit()
        self._logger.warning(
            event=EventNames.JOB_FAILED,
            job_id=saved.id,
            queue=job.queue.value,
            status=saved.status.value,
            error=error,
        )
        return saved

    async def move_to_dead_letter(self, job: Job) -> Job:
        job.move_to_dead_letter()
        async with self._uow_factory() as uow:
            saved = await uow.jobs.save(job)
            await uow.commit()
        self._logger.warning(
            event=EventNames.JOB_FAILED,
            job_id=saved.id,
            queue=job.queue.value,
            status=JobStatus.DEAD_LETTER.value,
        )
        return saved
