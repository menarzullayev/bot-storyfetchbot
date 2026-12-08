"""Provider framework tests — STORY-40..44."""

from __future__ import annotations

from typing import Any, cast

import pytest

from storyfetch.modules.story.application.contracts.types import ProviderHealthStatus, StoryMetadata
from storyfetch.modules.story.infrastructure.providers.registry import (
    ProviderNotFoundError,
    ProviderRegistry,
)
from storyfetch.modules.story.infrastructure.providers.story.v1 import StoryProviderV1
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database


class _StubStoryProvider:
    name = "story"
    version = "test"

    async def resolve(self, target: ResolvedTarget, session_id: int) -> ResolvedTarget:
        return target

    async def fetch(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> StoryMetadata:
        return StoryMetadata(
            target_telegram_user_id=target.telegram_user_id,
            stories=(),
            latest_story_id=None,
        )

    async def download(self, target: ResolvedTarget, session_id: int, story_id: int) -> object:
        raise NotImplementedError

    def watch_capable(self) -> bool:
        return True

    async def validate(self) -> bool:
        return True

    async def health_check(self) -> object:
        from storyfetch.modules.story.application.contracts.types import ProviderHealth

        return ProviderHealth(status=ProviderHealthStatus.HEALTHY)


@pytest.mark.asyncio
class TestProviderFramework:
    async def test_runtime_registry(self) -> None:
        registry = ProviderRegistry()
        provider = _StubStoryProvider()
        registry.register(cast(Any, provider))
        assert registry.get("story", "test") is cast(Any, provider)
        with pytest.raises(ProviderNotFoundError):
            registry.get("missing", "1")

    async def test_provider_registry_db_sync(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        stub = _StubStoryProvider()
        services.runtime_provider_registry.register(cast(Any, stub))
        await services.provider_registry.register_provider(cast(Any, stub), enabled=True)

        entries = await services.provider_registry.list_enabled()
        assert any(e.provider_name == "story" and e.provider_version == "test" for e in entries)

    async def test_story_provider_v1_metadata(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        provider = StoryProviderV1(
            container.services.userbot_manager,
            container.services.temp_storage,
        )
        assert provider.name == "story"
        assert provider.version == "1"
        assert provider.watch_capable() is True
        health = await provider.health_check()
        assert health.status == ProviderHealthStatus.HEALTHY

    async def test_provider_manager_health_check(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container = Container.create(settings)
        container.mark_ready()
        services = container.services
        stub = _StubStoryProvider()
        services.runtime_provider_registry.register(cast(Any, stub))
        await services.provider_registry.register_provider(cast(Any, stub), enabled=True)
        results = await services.provider_manager.health_check_all()
        assert "story@test" in results

    async def test_disable_provider(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        stub = _StubStoryProvider()
        services.runtime_provider_registry.register(cast(Any, stub))
        await services.provider_registry.register_provider(cast(Any, stub), enabled=True)
        await services.provider_registry.disable("story", "test")
        assert await services.provider_manager.get_story_provider() is None
