"""Entitlement aggregate — dynamic capability and limits (STORY-17, ADR-049).

Rules:
- Entitlement represents capability, not payment or subscription (ADR-049).
- ``value`` is opaque string — callers interpret per ``key``.
- Active state is derived from ``expires_at``, not a separate status column.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(slots=True)
class Entitlement:
    """User capability grant — key/value pair with optional expiry."""

    id: int | None
    user_id: int
    key: str
    value: str
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime

    def is_active(self, *, at: datetime | None = None) -> bool:
        moment = at or datetime.now(UTC)
        if self.expires_at is None:
            return True
        return self.expires_at > moment

    def revoke(self, *, at: datetime | None = None) -> None:
        """Expire entitlement immediately."""
        self.expires_at = at or datetime.now(UTC)
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
