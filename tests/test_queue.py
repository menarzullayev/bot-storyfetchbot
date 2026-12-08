"""Queue system tests — STORY-70..78."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from storyfetch.modules.jobs.application.retry import compute_retry_delay, next_retry_at
from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import JobQueue, JobStatus
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database


@pytest.fixture
async def queue_service(alembic_db: str) -> JobQueueService:
    await startup_database(alembic_db)
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.services.queue


class TestRetryEngine:
    def test_exponential_backoff(self) -> None:
        assert compute_retry_delay(1).total_seconds() == 30
        assert compute_retry_delay(2).total_seconds() == 60
        assert compute_retry_delay(10).total_seconds() == 3600

    def test_next_retry_at_is_future(self) -> None:
        before = datetime.now(UTC)
        retry = next_retry_at(1)
        assert retry > before


@pytest.mark.asyncio
class TestJobQueueService:
    async def test_enqueue_and_claim(self, queue_service: JobQueueService) -> None:
        job = await queue_service.enqueue(
            JobQueue.MEDIA_FREE,
            "download",
            {"raw_input": "@user", "session_id": 1, "story_id": 10},
        )
        assert job.id is not None
        assert job.status == JobStatus.PENDING

        claimed = await queue_service.claim_next(JobQueue.MEDIA_FREE)
        assert len(claimed) == 1
        assert claimed[0].status == JobStatus.RUNNING
        assert claimed[0].attempts == 1

    async def test_complete_job(self, queue_service: JobQueueService) -> None:
        await queue_service.enqueue(JobQueue.WATCH_CHECK, "check", {"target_id": 1})
        claimed = await queue_service.claim_next(JobQueue.WATCH_CHECK)
        completed = await queue_service.complete(claimed[0])
        assert completed.status == JobStatus.COMPLETED

    async def test_fail_with_retry(self, queue_service: JobQueueService) -> None:
        await queue_service.enqueue(
            JobQueue.MAINTENANCE,
            "cleanup",
            {"task_type": "temp_cleanup"},
            max_attempts=3,
        )
        claimed = await queue_service.claim_next(JobQueue.MAINTENANCE)
        failed = await queue_service.fail(claimed[0], error="transient")
        assert failed.status == JobStatus.PENDING
        assert failed.scheduled_at is not None

    async def test_dead_letter_after_max_attempts(self, queue_service: JobQueueService) -> None:
        await queue_service.enqueue(
            JobQueue.ADMIN_TASKS,
            "noop",
            {},
            max_attempts=1,
        )
        claimed = await queue_service.claim_next(JobQueue.ADMIN_TASKS)
        failed = await queue_service.fail(claimed[0], error="fatal")
        assert failed.status == JobStatus.DEAD_LETTER

    async def test_all_six_queues(self, queue_service: JobQueueService) -> None:
        for queue in JobQueue:
            job = await queue_service.enqueue(queue, "test", {"queue": queue.value})
            assert job.queue == queue

    async def test_scheduled_job_not_claimed_early(self, queue_service: JobQueueService) -> None:
        future = datetime.now(UTC) + timedelta(hours=1)
        await queue_service.enqueue(
            JobQueue.WATCH_NOTIFY,
            "notify",
            {"watch_id": 1, "story_id": 2},
            scheduled_at=future,
        )
        claimed = await queue_service.claim_next(JobQueue.WATCH_NOTIFY)
        assert claimed == []
