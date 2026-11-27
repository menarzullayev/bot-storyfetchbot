"""Session capability model (STORY-81)."""

from __future__ import annotations

from enum import StrEnum


class SessionCapability(StrEnum):
    DOWNLOAD = "download"
    WATCH = "watch"
    PROFILE = "profile"


DEFAULT_SESSION_CAPABILITIES: list[str] = [
    SessionCapability.DOWNLOAD.value,
    SessionCapability.WATCH.value,
    SessionCapability.PROFILE.value,
]


def has_capability(capabilities: list[str], required: SessionCapability) -> bool:
    return required.value in capabilities
