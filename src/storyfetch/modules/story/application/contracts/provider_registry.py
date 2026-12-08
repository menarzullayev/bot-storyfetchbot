"""Provider registry repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.story.domain.provider_registry import ProviderRegistry


class ProviderRegistryRepository(Protocol):
    async def get_by_id(self, registry_id: int) -> ProviderRegistry | None: ...

    async def get_by_name_version(
        self,
        provider_name: str,
        provider_version: str,
    ) -> ProviderRegistry | None: ...

    async def list_enabled(self) -> list[ProviderRegistry]: ...

    async def add(self, entry: ProviderRegistry) -> ProviderRegistry: ...

    async def save(self, entry: ProviderRegistry) -> ProviderRegistry: ...
