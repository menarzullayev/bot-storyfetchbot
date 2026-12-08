"""Storage cleanup service — TTL and orphan removal (STORY-62)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from storyfetch.modules.jobs.domain.job import JobQueue, JobStatus
from storyfetch.modules.storage.infrastructure.temp import TempStorageManager
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger


@dataclass(frozen=True, slots=True)
class CleanupResult:
    expired_removed: tuple[Path, ...]
    orphans_removed: tuple[Path, ...]

    @property
    def total_removed(self) -> int:
        return len(self.expired_removed) + len(self.orphans_removed)


class CleanupService:
    """Removes expired temp media and filesystem orphans."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        temp_storage: TempStorageManager,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._temp_storage = temp_storage
        self._logger = logger or get_logger("storyfetch.modules.storage.application.cleanup")

    async def cleanup_expired(self, *, now: datetime | None = None) -> list[Path]:
        del self._settings
        return await asyncio.to_thread(self._temp_storage.cleanup_expired, now=now)

    async def cleanup_orphans(
        self,
        *,
        now: datetime | None = None,
        protected_story_ids: frozenset[int] | None = None,
    ) -> list[Path]:
        del now
        protected = protected_story_ids or frozenset()
        return await asyncio.to_thread(
            self._remove_orphans,
            protected,
        )

    async def run(self, *, now: datetime | None = None) -> CleanupResult:
        protected = await self._active_story_ids()
        expired = await self.cleanup_expired(now=now)
        expired_paths = {path.resolve() for path in expired}
        orphans = await self.cleanup_orphans(now=now, protected_story_ids=protected)
        orphans = [path for path in orphans if path.resolve() not in expired_paths]
        return CleanupResult(
            expired_removed=tuple(expired),
            orphans_removed=tuple(orphans),
        )

    async def _active_story_ids(self) -> frozenset[int]:
        story_ids: set[int] = set()
        async with self._uow_factory() as uow:
            for queue in (JobQueue.MEDIA_FREE, JobQueue.MEDIA_PREMIUM):
                running = await uow.jobs.list_by_status(queue, JobStatus.RUNNING)
                for job in running:
                    story_id = job.payload.get("story_id")
                    if story_id is not None:
                        story_ids.add(int(story_id))
        return frozenset(story_ids)

    def _remove_orphans(self, protected_story_ids: frozenset[int]) -> list[Path]:
        removed: list[Path] = []
        root = self._temp_storage.root
        if not root.exists():
            return removed
        for path in root.iterdir():
            if path.is_dir():
                self._delete_tree(path, removed)
                continue
            if not path.is_file():
                continue
            if self._should_remove_orphan(path, protected_story_ids):
                path.unlink(missing_ok=True)
                removed.append(path)
        return removed

    def _should_remove_orphan(self, path: Path, protected_story_ids: frozenset[int]) -> bool:
        story_id = self._temp_storage.story_id_from_path(path)
        if story_id is not None and story_id in protected_story_ids:
            return False
        if path.stat().st_size == 0:
            return True
        return not self._temp_storage.is_managed_file(path)

    def _delete_tree(self, path: Path, removed: list[Path]) -> None:
        for child in path.rglob("*"):
            if child.is_file():
                child.unlink(missing_ok=True)
                removed.append(child)
        for child in sorted(path.rglob("*"), reverse=True):
            if child.is_dir():
                child.rmdir()
        path.rmdir()
