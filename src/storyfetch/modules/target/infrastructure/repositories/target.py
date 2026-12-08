"""SQLAlchemy TargetRepository."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.target.domain.target import Target, TargetEntityType, TargetStatus
from storyfetch.modules.target.infrastructure.models.target import TargetModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_target_to_model,
    target_to_domain,
    target_to_model,
)


class SQLAlchemyTargetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, target_id: int) -> Target | None:
        row = await self._session.get(TargetModel, target_id)
        return target_to_domain(row) if row is not None else None

    async def get_by_identity(
        self,
        entity_type: TargetEntityType,
        telegram_user_id: int,
    ) -> Target | None:
        result = await self._session.execute(
            select(TargetModel).where(
                TargetModel.entity_type == entity_type,
                TargetModel.telegram_user_id == telegram_user_id,
            )
        )
        row = result.scalar_one_or_none()
        return target_to_domain(row) if row is not None else None

    async def list_due_for_check(self, before: datetime, *, limit: int = 100) -> list[Target]:
        result = await self._session.execute(
            select(TargetModel)
            .where(
                TargetModel.status == TargetStatus.ACTIVE,
                or_(
                    TargetModel.last_check_at.is_(None),
                    TargetModel.last_check_at <= before,
                ),
            )
            .order_by(TargetModel.last_check_at.nulls_first())
            .limit(limit)
        )
        return [target_to_domain(row) for row in result.scalars()]

    async def list_by_status(self, status: TargetStatus, *, limit: int = 100) -> list[Target]:
        result = await self._session.execute(
            select(TargetModel).where(TargetModel.status == status).limit(limit)
        )
        return [target_to_domain(row) for row in result.scalars()]

    async def add(self, target: Target) -> Target:
        require_new_entity(target.id, "target")
        row = await flush_new(self._session, target_to_model(target))
        await self._session.refresh(row)
        return target_to_domain(row)

    async def save(self, target: Target) -> Target:
        entity_id = require_existing_entity(target.id, "target")
        row = await require_row(self._session, TargetModel, entity_id)
        apply_target_to_model(target, row)
        await self._session.flush()
        await self._session.refresh(row)
        return target_to_domain(row)
