"""Provider registry aggregate — provider metadata only (STORY-19, ADR-051).

Rules:
- Registry stores registration metadata only — implementation lives in ``providers/`` (ADR-051).
- UNIQUE ``(provider_name, provider_version)``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(slots=True)
class ProviderRegistry:
    """Registered provider version — enable/disable without code changes."""

    id: int | None
    provider_name: str
    provider_version: str
    enabled: bool
    created_at: datetime
    updated_at: datetime

    def enable(self) -> None:
        self.enabled = True
        self._touch()

    def disable(self) -> None:
        self.enabled = False
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
