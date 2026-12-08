"""Temporary media storage — TTL-based filesystem (STORY-54, ADR-015)."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from storyfetch.shared.config.models import Settings

MANAGED_FILENAME = re.compile(r"^\d+_[0-9a-f]{32}\.[^.]+$")


@dataclass(frozen=True, slots=True)
class StoredMedia:
    path: Path
    story_id: int
    size_bytes: int
    expires_at: datetime


class TempStorageManager:
    """Filesystem temp storage with TTL — no permanent media."""

    def __init__(self, settings: Settings) -> None:
        self._root = settings.storage.root / "temp"
        self._ttl = timedelta(seconds=settings.storage.media_ttl_seconds)

    @property
    def root(self) -> Path:
        return self._root

    @property
    def ttl(self) -> timedelta:
        return self._ttl

    def is_managed_file(self, path: Path) -> bool:
        return path.is_file() and MANAGED_FILENAME.match(path.name) is not None

    @staticmethod
    def story_id_from_path(path: Path) -> int | None:
        if not MANAGED_FILENAME.match(path.name):
            return None
        prefix = path.name.split("_", 1)[0]
        try:
            return int(prefix)
        except ValueError:
            return None

    def iter_files(self) -> list[Path]:
        if not self._root.exists():
            return []
        return [path for path in self._root.iterdir() if path.is_file()]

    def allocate_path(self, *, story_id: int, extension: str) -> Path:
        self._root.mkdir(parents=True, exist_ok=True)
        safe_ext = extension if extension.startswith(".") else f".{extension}"
        filename = f"{story_id}_{uuid.uuid4().hex}{safe_ext}"
        return self._root / filename

    def register(self, path: Path, *, story_id: int) -> StoredMedia:
        size_bytes = path.stat().st_size if path.exists() else 0
        expires_at = datetime.now(UTC) + self._ttl
        return StoredMedia(
            path=path,
            story_id=story_id,
            size_bytes=size_bytes,
            expires_at=expires_at,
        )

    def cleanup_expired(self, *, now: datetime | None = None) -> list[Path]:
        """Remove files older than TTL based on mtime."""
        if not self._root.exists():
            return []
        cutoff = (now or datetime.now(UTC)) - self._ttl
        removed: list[Path] = []
        for path in self._root.iterdir():
            if not path.is_file():
                continue
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
            if mtime < cutoff:
                path.unlink(missing_ok=True)
                removed.append(path)
        return removed
