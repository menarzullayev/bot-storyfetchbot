"""Resolver types — canonical identity output (STORY-37, ADR-009)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from storyfetch.modules.target.domain.target import TargetEntityType


class ResolverInputType(StrEnum):
    USERNAME = "username"
    STORY_LINK = "story_link"
    PROFILE_LINK = "profile_link"
    CONTACT = "contact"
    USER_SHARE = "user_share"
    TELEGRAM_USER_ID = "telegram_user_id"


@dataclass(frozen=True, slots=True)
class ResolvedTarget:
    """Canonical identity — telegram_user_id is the source of truth (ADR-009)."""

    telegram_user_id: int
    username: str | None
    title: str | None
    entity_type: TargetEntityType


@dataclass(frozen=True, slots=True)
class UsernameLookupResult:
    """Result from Telegram username → user id lookup."""

    telegram_user_id: int
    username: str | None
    title: str | None
    entity_type: TargetEntityType
