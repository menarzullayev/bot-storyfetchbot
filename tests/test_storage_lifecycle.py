"""Storage lifecycle tests — STORY-61..63."""

from __future__ import annotations

import os
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest

from storyfetch.modules.jobs.domain.job import JobQueue, JobStatus
from storyfetch.modules.storage.application.cleanup import CleanupService
from storyfetch.modules.storage.application.lifecycle import STORAGE_CLEANUP_TASK
from storyfetch.modules.storage.application.retention import RetentionService
from storyfetch.modules.storage.infrastructure.temp import TempStorageManager
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database
from storyfetch.shared.logging.events import EventNames

pytestmark = pytest.mark.usefixtures("settings_env")


def _touch_old(path: Path, *, age_seconds: int) -> None:
    old_time = time.time() - age_seconds
    os.utime(path, (old_time, old_time))


class TestTempStorageManager:
    def test_is_managed_file(self, tmp_path: Path) -> None:
        settings = load_settings()
        manager = TempStorageManager(settings)
        manager._root = tmp_path
        valid = tmp_path / f"42_{uuid.uuid4().hex}.mp4"
        valid.write_bytes(b"x")
        invalid = tmp_path / "orphan.bin"
        invalid.write_bytes(b"x")
        assert manager.is_managed_file(valid)
        assert not manager.is_managed_file(invalid)
        assert manager.story_id_from_path(valid) == 42
        assert manager.story_id_from_path(invalid) is None


@pytest.mark.asyncio
class TestCleanupService:
    async def test_cleanup_expired_removes_old_files(self, tmp_path: Path) -> None:
        settings = load_settings()
        manager = TempStorageManager(settings)
        manager._root = tmp_path
        old_file = tmp_path / f"10_{uuid.uuid4().hex}.mp4"
        old_file.write_bytes(b"old")
        fresh_file = tmp_path / f"11_{uuid.uuid4().hex}.mp4"
        fresh_file.write_bytes(b"fresh")
        _touch_old(old_file, age_seconds=90000)

        cleanup = CleanupService(settings, cast(Any, lambda: None), manager)
        removed = await cleanup.cleanup_expired()
        assert old_file in removed
        assert not old_file.exists()
        assert fresh_file.exists()

    async def test_cleanup_orphans_removes_unmanaged_and_empty(
        self, alembic_db: str, tmp_path: Path
    ) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        manager = TempStorageManager(settings)
        manager._root = tmp_path
        orphan = tmp_path / "leftover.bin"
        orphan.write_bytes(b"orphan")
        empty = tmp_path / f"12_{uuid.uuid4().hex}.mp4"
        empty.write_bytes(b"")
        valid = tmp_path / f"13_{uuid.uuid4().hex}.mp4"
        valid.write_bytes(b"valid")

        cleanup = CleanupService(settings, container.unit_of_work, manager)
        removed = await cleanup.cleanup_orphans()
        assert orphan in removed
        assert empty in removed
        assert valid not in removed
        assert not orphan.exists()
        assert not empty.exists()
        assert valid.exists()


@pytest.mark.asyncio
class TestRetentionService:
    async def test_enforce_removes_files_past_ttl(self, tmp_path: Path) -> None:
        settings = load_settings()
        manager = TempStorageManager(settings)
        manager._root = tmp_path
        expired = tmp_path / f"20_{uuid.uuid4().hex}.jpg"
        expired.write_bytes(b"expired")
        _touch_old(expired, age_seconds=90000)
        kept = tmp_path / f"21_{uuid.uuid4().hex}.jpg"
        kept.write_bytes(b"kept")

        retention = RetentionService(settings, manager)
        result = await retention.enforce()
        assert expired in result.removed
        assert not expired.exists()
        assert kept.exists()
        assert result.remaining_files == 1
        assert result.remaining_bytes == len(b"kept")


@pytest.mark.asyncio
class TestLifecycleManager:
    async def test_run_cycle_emits_events(
        self, alembic_db: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        services.temp_storage._root = tmp_path
        old_file = tmp_path / f"30_{uuid.uuid4().hex}.mp4"
        old_file.write_bytes(b"old")
        _touch_old(old_file, age_seconds=90000)

        result = await services.lifecycle.run_cycle()
        assert result.total_removed >= 1
        assert not old_file.exists()

        output = capsys.readouterr().out
        assert EventNames.STORAGE_CLEANUP_STARTED.value in output
        assert EventNames.STORAGE_CLEANUP_COMPLETED.value in output

    async def test_schedule_next_enqueues_maintenance_job(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services

        job = await services.lifecycle.schedule_next()
        assert job is not None
        assert job.queue == JobQueue.MAINTENANCE
        assert job.payload["task_type"] == STORAGE_CLEANUP_TASK
        assert job.status == JobStatus.PENDING

        duplicate = await services.lifecycle.schedule_next()
        assert duplicate is None


@pytest.mark.asyncio
class TestStorageCleanupWorker:
    async def test_worker_processes_storage_cleanup(self, alembic_db: str, tmp_path: Path) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        services.temp_storage._root = tmp_path
        old_file = tmp_path / f"40_{uuid.uuid4().hex}.mp4"
        old_file.write_bytes(b"old")
        _touch_old(old_file, age_seconds=90000)

        worker = services.worker_runner.get_worker(JobQueue.MAINTENANCE)
        assert worker is not None
        job = await services.queue.enqueue(
            JobQueue.MAINTENANCE,
            STORAGE_CLEANUP_TASK,
            {"task_type": STORAGE_CLEANUP_TASK},
        )
        claimed = await services.queue.claim_next(JobQueue.MAINTENANCE)
        await worker.handle(claimed[0])
        await services.queue.complete(claimed[0])
        assert not old_file.exists()
        del job

    async def test_legacy_temp_cleanup_task_still_works(
        self, alembic_db: str, tmp_path: Path
    ) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        services.temp_storage._root = tmp_path
        old_file = tmp_path / f"50_{uuid.uuid4().hex}.mp4"
        old_file.write_bytes(b"old")
        _touch_old(old_file, age_seconds=90000)

        worker = services.worker_runner.get_worker(JobQueue.MAINTENANCE)
        assert worker is not None
        await services.queue.enqueue(
            JobQueue.MAINTENANCE,
            "temp_cleanup",
            {"task_type": "temp_cleanup"},
        )
        claimed = await services.queue.claim_next(JobQueue.MAINTENANCE)
        await worker.handle(claimed[0])
        assert not old_file.exists()

    async def test_storage_bounded_after_cycle(self, alembic_db: str, tmp_path: Path) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        manager = services.temp_storage
        manager._root = tmp_path
        ttl_seconds = settings.storage.media_ttl_seconds
        now = datetime.now(UTC)

        for index in range(3):
            path = tmp_path / f"{index}_{uuid.uuid4().hex}.mp4"
            path.write_bytes(b"data")
            age = ttl_seconds + 3600 + index
            os.utime(path, ((now - timedelta(seconds=age)).timestamp(),) * 2)

        fresh = tmp_path / f"99_{uuid.uuid4().hex}.mp4"
        fresh.write_bytes(b"fresh")

        await services.lifecycle.run_cycle(now=now)
        remaining = manager.iter_files()
        assert fresh in remaining
        assert len(remaining) == 1
