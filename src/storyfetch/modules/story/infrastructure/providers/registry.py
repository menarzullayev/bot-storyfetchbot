"""In-memory provider registry — maps name+version to implementation."""

from __future__ import annotations

from storyfetch.modules.story.application.contracts.provider import MediaProvider


class ProviderNotFoundError(LookupError):
    """Raised when a provider implementation is not registered."""


class ProviderRegistry:
    """Runtime registry of provider implementations (separate from DB metadata)."""

    def __init__(self) -> None:
        self._providers: dict[tuple[str, str], MediaProvider] = {}

    def register(self, provider: MediaProvider) -> None:
        key = (provider.name, provider.version)
        self._providers[key] = provider

    def get(self, name: str, version: str) -> MediaProvider:
        provider = self._providers.get((name, version))
        if provider is None:
            msg = f"Provider {name}@{version} is not registered"
            raise ProviderNotFoundError(msg)
        return provider

    def list_registered(self) -> list[MediaProvider]:
        return list(self._providers.values())

    def unregister(self, name: str, version: str) -> None:
        self._providers.pop((name, version), None)
