"""SQLAlchemy ProviderRegistryRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.story.domain.provider_registry import ProviderRegistry
from storyfetch.modules.story.infrastructure.models.provider_registry import ProviderRegistryModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_provider_registry_to_model,
    provider_registry_to_domain,
    provider_registry_to_model,
)


class SQLAlchemyProviderRegistryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, registry_id: int) -> ProviderRegistry | None:
        row = await self._session.get(ProviderRegistryModel, registry_id)
        return provider_registry_to_domain(row) if row is not None else None

    async def get_by_name_version(
        self,
        provider_name: str,
        provider_version: str,
    ) -> ProviderRegistry | None:
        result = await self._session.execute(
            select(ProviderRegistryModel).where(
                ProviderRegistryModel.provider_name == provider_name,
                ProviderRegistryModel.provider_version == provider_version,
            )
        )
        row = result.scalar_one_or_none()
        return provider_registry_to_domain(row) if row is not None else None

    async def list_enabled(self) -> list[ProviderRegistry]:
        result = await self._session.execute(
            select(ProviderRegistryModel)
            .where(ProviderRegistryModel.enabled.is_(True))
            .order_by(ProviderRegistryModel.provider_name, ProviderRegistryModel.provider_version)
        )
        return [provider_registry_to_domain(row) for row in result.scalars()]

    async def add(self, entry: ProviderRegistry) -> ProviderRegistry:
        require_new_entity(entry.id, "provider registry entry")
        row = await flush_new(self._session, provider_registry_to_model(entry))
        await self._session.refresh(row)
        return provider_registry_to_domain(row)

    async def save(self, entry: ProviderRegistry) -> ProviderRegistry:
        entity_id = require_existing_entity(entry.id, "provider registry entry")
        row = await require_row(self._session, ProviderRegistryModel, entity_id)
        apply_provider_registry_to_model(entry, row)
        await self._session.flush()
        await self._session.refresh(row)
        return provider_registry_to_domain(row)
