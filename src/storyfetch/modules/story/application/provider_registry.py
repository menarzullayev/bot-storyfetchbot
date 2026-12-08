"""Provider registry service — DB metadata + runtime registration (STORY-41)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.story.application.contracts.provider import MediaProvider
from storyfetch.modules.story.domain.provider_registry import (
    ProviderRegistry as ProviderRegistryEntry,
)
from storyfetch.modules.story.infrastructure.providers.registry import ProviderRegistry
from storyfetch.shared.db.uow import UnitOfWork


class ProviderRegistryService:
    """Syncs provider metadata in DB with runtime implementations."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        runtime_registry: ProviderRegistry,
    ) -> None:
        self._uow_factory = uow_factory
        self._runtime = runtime_registry

    async def register_provider(self, provider: MediaProvider, *, enabled: bool = True) -> None:
        self._runtime.register(provider)
        now = datetime.now(UTC)
        entry = ProviderRegistryEntry(
            id=None,
            provider_name=provider.name,
            provider_version=provider.version,
            enabled=enabled,
            created_at=now,
            updated_at=now,
        )
        async with self._uow_factory() as uow:
            existing = await uow.provider_registry.get_by_name_version(
                provider.name,
                provider.version,
            )
            if existing is None:
                await uow.provider_registry.add(entry)
            elif enabled and not existing.enabled:
                existing.enable()
                await uow.provider_registry.save(existing)
            elif not enabled and existing.enabled:
                existing.disable()
                await uow.provider_registry.save(existing)
            await uow.commit()

    async def list_enabled(self) -> list[ProviderRegistryEntry]:
        async with self._uow_factory() as uow:
            return await uow.provider_registry.list_enabled()

    async def enable(self, name: str, version: str) -> ProviderRegistryEntry:
        async with self._uow_factory() as uow:
            entry = await uow.provider_registry.get_by_name_version(name, version)
            if entry is None:
                msg = f"Provider {name}@{version} not found in registry"
                raise LookupError(msg)
            entry.enable()
            saved = await uow.provider_registry.save(entry)
            await uow.commit()
            return saved

    async def disable(self, name: str, version: str) -> ProviderRegistryEntry:
        async with self._uow_factory() as uow:
            entry = await uow.provider_registry.get_by_name_version(name, version)
            if entry is None:
                msg = f"Provider {name}@{version} not found in registry"
                raise LookupError(msg)
            entry.disable()
            saved = await uow.provider_registry.save(entry)
            await uow.commit()
            return saved

    def get_implementation(self, name: str, version: str) -> MediaProvider:
        return self._runtime.get(name, version)
