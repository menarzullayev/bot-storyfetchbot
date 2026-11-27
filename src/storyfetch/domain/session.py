"""Session aggregate — ownership, classification, encrypted secret (STORY-11, ADR-033/034).

Frozen aggregate — no metrics (health_score, trust_score, success_rate, flood_wait, etc.).

Rules:
- Only ``encrypted_session`` is stored — raw session strings are forbidden (ADR-033).
- ``owner_type=user`` requires ``owner_id`` → ``users.id``; shared/system → ``owner_id`` NULL.
- Capabilities are JSON list (MVP); metrics live in ``session_metrics`` later.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class SessionOwnerType(StrEnum):
    USER = "user"
    SHARED = "shared"
    SYSTEM = "system"


class SessionRiskTier(StrEnum):
    TRUSTED = "trusted"
    NORMAL = "normal"
    QUARANTINE = "quarantine"


class SessionStatus(StrEnum):
    ACTIVE = "active"
    COOLDOWN = "cooldown"
    DISABLED = "disabled"
    DELETED = "deleted"
    INVALID = "invalid"


class SessionValidationError(ValueError):
    """Raised when session invariants are violated."""


class SessionStatusTransitionError(ValueError):
    """Raised when a lifecycle transition is not allowed."""


DEFAULT_CAPABILITIES: list[str] = []


@dataclass(slots=True)
class Session:
    """Managed session — ownership + classification + encrypted secret only."""

    id: int | None
    owner_type: SessionOwnerType
    owner_id: int | None
    encrypted_session: str
    risk_tier: SessionRiskTier
    capabilities: list[str]
    status: SessionStatus
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        validate_ownership(self.owner_type, self.owner_id)
        if not self.encrypted_session.strip():
            msg = "encrypted_session is required"
            raise SessionValidationError(msg)

    def enter_cooldown(self) -> None:
        self._ensure_operable()
        self.status = SessionStatus.COOLDOWN
        self._touch()

    def activate(self) -> None:
        self._ensure_not_terminal()
        if self.status == SessionStatus.INVALID:
            msg = "Invalid sessions cannot be activated"
            raise SessionStatusTransitionError(msg)
        self.status = SessionStatus.ACTIVE
        self._touch()

    def disable(self) -> None:
        self._ensure_not_terminal()
        self.status = SessionStatus.DISABLED
        self._touch()

    def invalidate(self) -> None:
        self._ensure_not_terminal()
        self.status = SessionStatus.INVALID
        self._touch()

    def delete(self) -> None:
        self.status = SessionStatus.DELETED
        self._touch()

    def set_risk_tier(self, tier: SessionRiskTier) -> None:
        self._ensure_not_terminal()
        self.risk_tier = tier
        self._touch()

    def _ensure_operable(self) -> None:
        if self.status in (SessionStatus.DELETED, SessionStatus.INVALID):
            msg = f"Session is {self.status.value}"
            raise SessionStatusTransitionError(msg)

    def _ensure_not_terminal(self) -> None:
        if self.status == SessionStatus.DELETED:
            msg = "Session is deleted"
            raise SessionStatusTransitionError(msg)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)


def validate_ownership(owner_type: SessionOwnerType, owner_id: int | None) -> None:
    if owner_type == SessionOwnerType.USER:
        if owner_id is None:
            msg = "owner_id is required when owner_type is user"
            raise SessionValidationError(msg)
        return
    if owner_id is not None:
        msg = f"owner_id must be NULL when owner_type is {owner_type.value}"
        raise SessionValidationError(msg)
