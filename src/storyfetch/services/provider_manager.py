"""Provider manager — discovery, health checks, dispatch (STORY-42/43)."""

from __future__ import annotations

from collections.abc import Callable

from storyfetch.contracts.providers.provider import MediaProvider
from storyfetch.contracts.providers.types import ProviderHealth, ProviderHealthStatus, StoryMetadata
from storyfetch.contracts.resolvers.types import ResolvedTarget
from storyfetch.db.uow import UnitOfWork
from storyfetch.services.provider_registry import ProviderRegistryService


class ProviderManager:
    """Selects enabled providers and runs health checks."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        registry_service: ProviderRegistryService,
    ) -> None:
        self._uow_factory = uow_factory
        self._registry_service = registry_service

    async def list_available(self) -> list[MediaProvider]:
        entries = await self._registry_service.list_enabled()
        providers: list[MediaProvider] = []
        for entry in entries:
            try:
                providers.append(
                    self._registry_service.get_implementation(
                        entry.provider_name,
                        entry.provider_version,
                    )
                )
            except LookupError:
                continue
        return providers

    async def get_story_provider(self) -> MediaProvider | None:
        for provider in await self.list_available():
            if provider.name == "story" and provider.watch_capable():
                return provider
        for provider in await self.list_available():
            if provider.name == "story":
                return provider
        return None

    async def health_check_all(self) -> dict[str, ProviderHealth]:
        results: dict[str, ProviderHealth] = {}
        for provider in await self.list_available():
            key = f"{provider.name}@{provider.version}"
            try:
                results[key] = await provider.health_check()
            except Exception as exc:
                results[key] = ProviderHealth(
                    status=ProviderHealthStatus.UNHEALTHY,
                    message=str(exc),
                )
        return results

    async def fetch_stories(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> tuple[MediaProvider, StoryMetadata]:
        provider = await self.get_story_provider()
        if provider is None:
            msg = "No story provider available"
            raise LookupError(msg)
        metadata = await provider.fetch(target, session_id, story_id=story_id)
        return provider, metadata
