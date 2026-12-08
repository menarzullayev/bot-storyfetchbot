"""Session repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)


class SessionRepository(Protocol):
    async def get_by_id(self, session_id: int) -> Session | None: ...

    async def list_by_owner(
        self,
        owner_type: SessionOwnerType,
        owner_id: int | None,
        *,
        status: SessionStatus | None = None,
    ) -> list[Session]: ...

    async def list_by_status(self, status: SessionStatus, *, limit: int = 100) -> list[Session]: ...

    async def list_by_risk_tier(
        self,
        risk_tier: SessionRiskTier,
        *,
        limit: int = 100,
    ) -> list[Session]: ...

    async def add(self, session: Session) -> Session: ...

    async def save(self, session: Session) -> Session: ...
