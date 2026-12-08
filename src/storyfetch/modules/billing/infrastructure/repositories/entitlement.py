"""SQLAlchemy EntitlementRepository."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.billing.domain.entitlement import Entitlement
from storyfetch.modules.billing.infrastructure.models.entitlement import EntitlementModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_entitlement_to_model,
    entitlement_to_domain,
    entitlement_to_model,
)


class SQLAlchemyEntitlementRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, entitlement_id: int) -> Entitlement | None:
        row = await self._session.get(EntitlementModel, entitlement_id)
        return entitlement_to_domain(row) if row is not None else None

    async def get_by_user_and_key(self, user_id: int, key: str) -> Entitlement | None:
        result = await self._session.execute(
            select(EntitlementModel).where(
                EntitlementModel.user_id == user_id,
                EntitlementModel.key == key,
            )
        )
        row = result.scalar_one_or_none()
        return entitlement_to_domain(row) if row is not None else None

    async def get_active_entitlements(
        self,
        user_id: int,
        *,
        at: datetime | None = None,
    ) -> list[Entitlement]:
        moment = at or datetime.now(UTC)
        result = await self._session.execute(
            select(EntitlementModel).where(
                EntitlementModel.user_id == user_id,
                or_(
                    EntitlementModel.expires_at.is_(None),
                    EntitlementModel.expires_at > moment,
                ),
            )
        )
        return [entitlement_to_domain(row) for row in result.scalars()]

    async def add(self, entitlement: Entitlement) -> Entitlement:
        require_new_entity(entitlement.id, "entitlement")
        row = await flush_new(self._session, entitlement_to_model(entitlement))
        await self._session.refresh(row)
        return entitlement_to_domain(row)

    async def save(self, entitlement: Entitlement) -> Entitlement:
        entity_id = require_existing_entity(entitlement.id, "entitlement")
        row = await require_row(self._session, EntitlementModel, entity_id)
        apply_entitlement_to_model(entitlement, row)
        await self._session.flush()
        await self._session.refresh(row)
        return entitlement_to_domain(row)
