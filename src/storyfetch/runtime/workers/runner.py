"""Worker runner — lifecycle management for all queue workers."""

from __future__ import annotations

from dataclasses import dataclass, field

from storyfetch.modules.jobs.domain.job import JobQueue
from storyfetch.runtime.workers.admin import AdminWorker
from storyfetch.runtime.workers.base import BaseWorker
from storyfetch.runtime.workers.media import MediaWorker
from storyfetch.runtime.workers.notification import NotificationWorker
from storyfetch.runtime.workers.storage_cleanup import StorageCleanupWorker
from storyfetch.runtime.workers.watch import WatchWorker


@dataclass
class WorkerRunner:
    """Starts and stops all registered workers."""

    workers: list[BaseWorker] = field(default_factory=list)

    async def start_all(self) -> None:
        for worker in self.workers:
            await worker.start()

    async def stop_all(self) -> None:
        for worker in reversed(self.workers):
            await worker.stop()

    def get_worker(self, queue: JobQueue) -> BaseWorker | None:
        for worker in self.workers:
            if worker.queue == queue:
                return worker
        return None


def build_worker_runner(
    *,
    media_free: MediaWorker,
    media_premium: MediaWorker,
    watch_check: WatchWorker,
    watch_notify: NotificationWorker,
    admin: AdminWorker,
    storage_cleanup: StorageCleanupWorker,
) -> WorkerRunner:
    return WorkerRunner(
        workers=[
            media_free,
            media_premium,
            watch_check,
            watch_notify,
            admin,
            storage_cleanup,
        ]
    )
