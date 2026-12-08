"""Notification contract types — payload schema and delivery results (STORY-120)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class NotificationType(StrEnum):
    WATCH_STORY = "watch_story"


@dataclass(frozen=True, slots=True)
class WatchStoryPayload:
    watch_id: int
    story_id: int
    target_id: int


@dataclass(frozen=True, slots=True)
class DeliveryMediaItem:
    local_path: str
    media_type: str
    caption: str | None = None


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    chat_id: int
    message_ids: tuple[int, ...]
    media_type: str


def parse_watch_story_payload(payload: dict[str, Any]) -> WatchStoryPayload:
    watch_id = payload.get("watch_id")
    story_id = payload.get("story_id")
    target_id = payload.get("target_id")
    if watch_id is None or story_id is None or target_id is None:
        msg = "watch_story payload requires watch_id, story_id, target_id"
        raise ValueError(msg)
    return WatchStoryPayload(
        watch_id=int(watch_id),
        story_id=int(story_id),
        target_id=int(target_id),
    )
