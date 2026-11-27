"""Provider types — media fetch/download payloads (EPIC-5/6)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ProviderHealthStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass(frozen=True, slots=True)
class ProviderHealth:
    status: ProviderHealthStatus
    message: str | None = None


@dataclass(frozen=True, slots=True)
class StoryMediaItem:
    story_id: int
    media_type: str
    file_id: str | None
    file_unique_id: str | None
    duration: int | None
    width: int | None
    height: int | None
    is_protected: bool
    caption: str | None
    date: datetime | None


@dataclass(frozen=True, slots=True)
class StoryMetadata:
    target_telegram_user_id: int
    stories: tuple[StoryMediaItem, ...]
    latest_story_id: int | None


@dataclass(frozen=True, slots=True)
class DownloadResult:
    story_id: int
    local_path: str
    media_type: str
    size_bytes: int
    expires_at: datetime
