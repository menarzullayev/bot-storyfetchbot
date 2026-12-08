"""SQLAlchemy SessionRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.infrastructure.models.session import SessionModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_session_to_model,
    session_to_domain,
    session_to_model,
)


class SQLAlchemySessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, session_id: int) -> Session | None:
        row = await self._session.get(SessionModel, session_id)
        return session_to_domain(row) if row is not None else None

    async def list_by_owner(
        self,
        owner_type: SessionOwnerType,
        owner_id: int | None,
        *,
        status: SessionStatus | None = None,
    ) -> list[Session]:
        stmt = select(SessionModel).where(
            SessionModel.owner_type == owner_type,
            SessionModel.owner_id == owner_id,
        )
        if status is not None:
            stmt = stmt.where(SessionModel.status == status)
        result = await self._session.execute(stmt)
        return [session_to_domain(row) for row in result.scalars()]

    async def list_by_status(self, status: SessionStatus, *, limit: int = 100) -> list[Session]:
        result = await self._session.execute(
            select(SessionModel).where(SessionModel.status == status).limit(limit)
        )
        return [session_to_domain(row) for row in result.scalars()]

    async def list_by_risk_tier(
        self,
        risk_tier: SessionRiskTier,
        *,
        limit: int = 100,
    ) -> list[Session]:
        result = await self._session.execute(
            select(SessionModel).where(SessionModel.risk_tier == risk_tier).limit(limit)
        )
        return [session_to_domain(row) for row in result.scalars()]

    async def add(self, session: Session) -> Session:
        require_new_entity(session.id, "session")
        row = await flush_new(self._session, session_to_model(session))
        await self._session.refresh(row)
        return session_to_domain(row)

    async def save(self, session: Session) -> Session:
        entity_id = require_existing_entity(session.id, "session")
        row = await require_row(self._session, SessionModel, entity_id)
        apply_session_to_model(session, row)
        await self._session.flush()
        await self._session.refresh(row)
        return session_to_domain(row)
