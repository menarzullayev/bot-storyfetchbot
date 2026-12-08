"""Worker lifecycle tests — STORY-70..78."""

from __future__ import annotations

from pathlib import Path

import pytest

from storyfetch.modules.jobs.domain.job import JobQueue
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database


@pytest.mark.asyncio
class TestWorkers:
    async def test_worker_runner_has_all_six_queues(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        runner = container.services.worker_runner
        for queue in JobQueue:
            assert runner.get_worker(queue) is not None

    async def test_maintenance_worker_processes_cleanup(
        self, alembic_db: str, tmp_path: Path
    ) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        temp_root = tmp_path / "temp"
        temp_root.mkdir()
        old_file = temp_root / "old.bin"
        old_file.write_bytes(b"data")
        import os
        import time

        old_time = time.time() - 90000
        os.utime(old_file, (old_time, old_time))

        services.temp_storage._root = temp_root
        worker = services.worker_runner.get_worker(JobQueue.MAINTENANCE)
        assert worker is not None
        await services.queue.enqueue(
            JobQueue.MAINTENANCE,
            "temp_cleanup",
            {"task_type": "temp_cleanup"},
        )
        claimed = await services.queue.claim_next(JobQueue.MAINTENANCE)
        await worker.handle(claimed[0])
        await services.queue.complete(claimed[0])
        assert not old_file.exists()

    async def test_admin_worker_handles_job(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        await services.queue.enqueue(
            JobQueue.ADMIN_TASKS,
            "noop",
            {"task_type": "health_check"},
        )
        worker = services.worker_runner.get_worker(JobQueue.ADMIN_TASKS)
        assert worker is not None
        count = await worker.process_once()
        assert count == 1
