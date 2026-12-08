"""Retention enforcement — bounded temp storage (STORY-63)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from storyfetch.modules.storage.infrastructure.temp import TempStorageManager
from storyfetch.shared.config.models import Settings


@dataclass(frozen=True, slots=True)
class RetentionResult:
    removed: tuple[Path, ...]
    remaining_bytes: int
    remaining_files: int


class RetentionService:
    """Ensures temp media never exceeds configured TTL retention."""

    def __init__(
        self,
        settings: Settings,
        temp_storage: TempStorageManager,
    ) -> None:
        self._settings = settings
        self._temp_storage = temp_storage

    async def enforce(self, *, now: datetime | None = None) -> RetentionResult:
        removed, remaining_bytes, remaining_files = await asyncio.to_thread(
            self._enforce_sync,
            now,
        )
        return RetentionResult(
            removed=tuple(removed),
            remaining_bytes=remaining_bytes,
            remaining_files=remaining_files,
        )

    def _enforce_sync(
        self,
        now: datetime | None,
    ) -> tuple[list[Path], int, int]:
        current = now or datetime.now(UTC)
        cutoff = current - self._temp_storage.ttl
        removed: list[Path] = []
        remaining_bytes = 0
        remaining_files = 0
        for path in self._temp_storage.iter_files():
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
            if mtime < cutoff:
                path.unlink(missing_ok=True)
                removed.append(path)
                continue
            remaining_files += 1
            remaining_bytes += path.stat().st_size
        del self._settings
        return removed, remaining_bytes, remaining_files
