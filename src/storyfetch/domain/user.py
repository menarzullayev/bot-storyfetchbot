"""User aggregate — platform identity (STORY-10, ADR-032 + variant D).

Frozen aggregate — no premium billing counters, analytics counters, or referral fields.

Rules:
- ``telegram_user_id`` is the canonical identity; ``username`` is informational snapshot only.
- ``language`` is app locale (uz/ru/en); ``language_code`` is raw Telegram IETF tag.
- ``last_start_payload`` / ``first_start_payload`` — /start deep-link attribution.
- ``first_download_at`` — first successful story download (progressive onboarding).
- Timestamps are timezone-aware (UTC); never use ``datetime.utcnow()``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class UserStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BANNED = "banned"
    DELETED = "deleted"


class UserStatusTransitionError(ValueError):
    """Raised when a lifecycle transition is not allowed."""


@dataclass(slots=True)
class User:
    """Platform user — identity, profile, preferences, lifecycle.

    Not included (by design): premium, subscriptions, entitlements, counters.
    """

    id: int | None
    telegram_user_id: int
    username: str | None
    first_name: str | None
    last_name: str | None
    language: str
    status: UserStatus
    created_at: datetime
    updated_at: datetime
    # Telegram extended profile (variant D — /start upsert)
    language_code: str | None = None
    is_premium: bool | None = None
    is_bot: bool = False
    added_to_attachment_menu: bool | None = None
    last_start_payload: str | None = None
    first_start_payload: str | None = None
    last_seen_at: datetime | None = None
    first_download_at: datetime | None = None

    def suspend(self) -> None:
        self._ensure_not_deleted()
        if self.status == UserStatus.BANNED:
            msg = "Cannot suspend a banned user"
            raise UserStatusTransitionError(msg)
        self.status = UserStatus.SUSPENDED
        self._touch()

    def ban(self) -> None:
        self._ensure_not_deleted()
        self.status = UserStatus.BANNED
        self._touch()

    def activate(self) -> None:
        self._ensure_not_deleted()
        if self.status == UserStatus.BANNED:
            msg = "Cannot activate a banned user without admin review"
            raise UserStatusTransitionError(msg)
        self.status = UserStatus.ACTIVE
        self._touch()

    def delete(self) -> None:
        self.status = UserStatus.DELETED
        self._touch()

    def _ensure_not_deleted(self) -> None:
        if self.status == UserStatus.DELETED:
            msg = "User is deleted"
            raise UserStatusTransitionError(msg)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
