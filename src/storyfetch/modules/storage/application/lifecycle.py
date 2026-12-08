"""Storage lifecycle manager — orchestrates cleanup and scheduling (STORY-63)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus
from storyfetch.modules.storage.application.cleanup import CleanupResult, CleanupService
from storyfetch.modules.storage.application.retention import RetentionResult, RetentionService
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames

STORAGE_CLEANUP_TASK = "storage_cleanup"
LEGACY_TEMP_CLEANUP_TASK = "temp_cleanup"
CLEANUP_TASK_TYPES = frozenset({STORAGE_CLEANUP_TASK, LEGACY_TEMP_CLEANUP_TASK})
DEFAULT_CLEANUP_INTERVAL_SECONDS = 3600


@dataclass(frozen=True, slots=True)
class LifecycleResult:
    cleanup: CleanupResult
    retention: RetentionResult

    @property
    def total_removed(self) -> int:
        return self.cleanup.total_removed + len(self.retention.removed)


class LifecycleManager:
    """Runs storage cleanup cycles and schedules maintenance jobs."""

    def __init__(
        self,
        settings: Settings,
        cleanup_service: CleanupService,
        retention_service: RetentionService,
        queue_service: JobQueueService,
        uow_factory: Callable[[], UnitOfWork],
        logger: StructuredLogger | None = None,
    ) -> None:
        self._settings = settings
        self._cleanup = cleanup_service
        self._retention = retention_service
        self._queue_service = queue_service
        self._uow_factory = uow_factory
        self._logger = logger or get_logger("storyfetch.modules.storage.application.lifecycle")

    async def run_cycle(self, *, now: datetime | None = None) -> LifecycleResult:
        self._logger.info(event=EventNames.STORAGE_CLEANUP_STARTED)
        try:
            cleanup = await self._cleanup.run(now=now)
            retention = await self._retention.enforce(now=now)
            result = LifecycleResult(cleanup=cleanup, retention=retention)
            self._logger.info(
                event=EventNames.STORAGE_CLEANUP_COMPLETED,
                expired_removed=len(cleanup.expired_removed),
                orphans_removed=len(cleanup.orphans_removed),
                retention_removed=len(retention.removed),
                total_removed=result.total_removed,
                remaining_files=retention.remaining_files,
                remaining_bytes=retention.remaining_bytes,
            )
            return result
        except Exception:
            self._logger.error(event=EventNames.STORAGE_CLEANUP_FAILED)
            raise

    async def schedule_next(self, *, now: datetime | None = None) -> Job | None:
        current = now or datetime.now(UTC)
        if await self._has_pending_cleanup():
            return None
        interval = self._cleanup_interval_seconds()
        return await self._queue_service.enqueue(
            JobQueue.MAINTENANCE,
            STORAGE_CLEANUP_TASK,
            {"task_type": STORAGE_CLEANUP_TASK},
            scheduled_at=current + timedelta(seconds=interval),
        )

    async def ensure_scheduled(self) -> Job | None:
        if await self._has_pending_cleanup():
            return None
        return await self.schedule_next()

    def _cleanup_interval_seconds(self) -> int:
        ttl = self._settings.storage.media_ttl_seconds
        return min(DEFAULT_CLEANUP_INTERVAL_SECONDS, max(300, ttl // 24))

    async def _has_pending_cleanup(self) -> bool:
        async with self._uow_factory() as uow:
            pending = await uow.jobs.list_by_status(
                JobQueue.MAINTENANCE,
                JobStatus.PENDING,
                limit=100,
            )
            running = await uow.jobs.list_by_status(
                JobQueue.MAINTENANCE,
                JobStatus.RUNNING,
                limit=100,
            )
        for job in (*pending, *running):
            task_type = job.payload.get("task_type", STORAGE_CLEANUP_TASK)
            if task_type in CLEANUP_TASK_TYPES:
                return True
        return False
