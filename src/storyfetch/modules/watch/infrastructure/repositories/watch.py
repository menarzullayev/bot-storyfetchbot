"""SQLAlchemy WatchRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.watch.domain.watch import Watch, WatchStatus
from storyfetch.modules.watch.infrastructure.models.watch import WatchModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_watch_to_model,
    watch_to_domain,
    watch_to_model,
)


class SQLAlchemyWatchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, watch_id: int) -> Watch | None:
        row = await self._session.get(WatchModel, watch_id)
        return watch_to_domain(row) if row is not None else None

    async def get_by_user_and_target(self, user_id: int, target_id: int) -> Watch | None:
        result = await self._session.execute(
            select(WatchModel).where(
                WatchModel.user_id == user_id,
                WatchModel.target_id == target_id,
            )
        )
        row = result.scalar_one_or_none()
        return watch_to_domain(row) if row is not None else None

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: WatchStatus | None = None,
    ) -> list[Watch]:
        stmt = select(WatchModel).where(WatchModel.user_id == user_id)
        if status is not None:
            stmt = stmt.where(WatchModel.status == status)
        result = await self._session.execute(stmt)
        return [watch_to_domain(row) for row in result.scalars()]

    async def list_by_target(
        self,
        target_id: int,
        *,
        status: WatchStatus | None = None,
    ) -> list[Watch]:
        stmt = select(WatchModel).where(WatchModel.target_id == target_id)
        if status is not None:
            stmt = stmt.where(WatchModel.status == status)
        result = await self._session.execute(stmt)
        return [watch_to_domain(row) for row in result.scalars()]

    async def add(self, watch: Watch) -> Watch:
        require_new_entity(watch.id, "watch")
        row = await flush_new(self._session, watch_to_model(watch))
        await self._session.refresh(row)
        return watch_to_domain(row)

    async def save(self, watch: Watch) -> Watch:
        entity_id = require_existing_entity(watch.id, "watch")
        row = await require_row(self._session, WatchModel, entity_id)
        apply_watch_to_model(watch, row)
        await self._session.flush()
        await self._session.refresh(row)
        return watch_to_domain(row)
