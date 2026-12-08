"""Tests for STORY-14 Job aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus, JobStatusTransitionError
from storyfetch.modules.jobs.infrastructure.models.job import JobModel
from storyfetch.shared.db.lifecycle import get_session_factory, shutdown_database, startup_database

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VALID_ENV = """
APP_ENV=dev
MASTER_BOT_TOKEN=123456789:AAFakeTokenForTestsOnly
MASTER_BOT_USERNAME=StoryFetchBot
MASTER_TELEGRAM_API_ID=12345678
MASTER_TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
MASTER_ENCRYPTION_KEY=01234567890123456789012345678901
STORAGE_ROOT=./data/test
ROOT_ADMINS_IDS=111
ADMINS_IDS=111
"""


@pytest.fixture
def alembic_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Config, str]:
    db_path = tmp_path / "jobs_test.db"
    database_url = f"sqlite+aiosqlite:///{db_path}"

    env_path = tmp_path / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\nDATABASE_URL={database_url}\n", encoding="utf-8")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("STORYFETCH_ENV_FILE", str(env_path))

    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    command.upgrade(cfg, "head")
    return cfg, database_url


@pytest.fixture
async def db_session(alembic_setup: tuple[Config, str]) -> AsyncIterator[AsyncSession]:
    _, database_url = alembic_setup
    await startup_database(database_url)
    factory = get_session_factory()
    async with factory() as session:
        yield session
    await shutdown_database()


def _domain_job(**overrides: object) -> Job:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "queue": JobQueue.WATCH_CHECK,
        "type": "check_target",
        "payload": {"target_id": 123},
        "status": JobStatus.PENDING,
        "attempts": 0,
        "max_attempts": 3,
        "scheduled_at": None,
        "started_at": None,
        "finished_at": None,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Job(**defaults)  # type: ignore[arg-type]


class TestJobDomain:
    def test_start_increments_attempts(self) -> None:
        job = _domain_job()
        job.start()
        assert job.attempts == 1
        assert job.status == JobStatus.RUNNING
        assert job.started_at is not None

    def test_complete_after_start(self) -> None:
        job = _domain_job()
        job.start()
        job.complete()
        assert job.status == JobStatus.COMPLETED
        assert job.finished_at is not None

    def test_record_failure_retries_with_schedule(self) -> None:
        job = _domain_job(max_attempts=3)
        job.start()
        retry_at = datetime.now(UTC) + timedelta(minutes=5)
        job.record_failure(retry_at=retry_at)
        assert job.status == JobStatus.PENDING
        assert job.scheduled_at == retry_at
        assert job.attempts == 1

    def test_dead_letter_when_max_attempts_reached(self) -> None:
        job = _domain_job(attempts=3, max_attempts=3, status=JobStatus.RUNNING)
        job.record_failure()
        assert job.status == JobStatus.DEAD_LETTER
        assert job.finished_at is not None

    def test_move_to_dead_letter(self) -> None:
        job = _domain_job(status=JobStatus.PENDING)
        job.move_to_dead_letter()
        assert job.status == JobStatus.DEAD_LETTER

    def test_schedule_future_execution(self) -> None:
        job = _domain_job()
        future = datetime.now(UTC) + timedelta(hours=1)
        job.schedule(future)
        assert job.scheduled_at == future
        assert job.status == JobStatus.PENDING

    def test_cannot_complete_pending_job(self) -> None:
        job = _domain_job()
        with pytest.raises(JobStatusTransitionError):
            job.complete()


@pytest.mark.asyncio
class TestJobTable:
    async def test_create_job(self, db_session: AsyncSession) -> None:
        row = JobModel(
            queue=JobQueue.MEDIA_FREE,
            type="download_story",
            payload={"target_id": 42, "user_id": 7},
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.status == JobStatus.PENDING
        assert row.attempts == 0
        assert row.max_attempts == 3

    async def test_all_queues_persist(self, db_session: AsyncSession) -> None:
        for index, queue in enumerate(JobQueue):
            db_session.add(
                JobModel(
                    queue=queue,
                    type=f"job_type_{index}",
                    payload={"index": index},
                )
            )
        await db_session.commit()

    async def test_payload_persistence(self, db_session: AsyncSession) -> None:
        payload = {"target_id": 123, "story_id": 500, "nested": {"a": 1}}
        row = JobModel(
            queue=JobQueue.WATCH_NOTIFY,
            type="send_notification",
            payload=payload,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.payload == payload

    async def test_scheduled_at_persistence(self, db_session: AsyncSession) -> None:
        scheduled = datetime.now(UTC) + timedelta(minutes=10)
        row = JobModel(
            queue=JobQueue.MAINTENANCE,
            type="cleanup_storage",
            payload={},
            scheduled_at=scheduled,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        stored = row.scheduled_at
        assert stored is not None
        if stored.tzinfo is None:
            stored = stored.replace(tzinfo=UTC)
        assert stored == scheduled
