"""Story service — resolve target, fetch metadata, download (STORY-50..56)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.story.application.contracts.types import DownloadResult, StoryMetadata
from storyfetch.modules.story.application.download import DownloadService
from storyfetch.modules.story.application.provider_manager import ProviderManager
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.modules.target.application.universal_resolver import UniversalResolverService
from storyfetch.modules.target.domain.target import Target, TargetStatus
from storyfetch.shared.db.uow import UnitOfWork


class StoryService:
    """End-to-end story operations — resolve → fetch → download."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        resolver: UniversalResolverService,
        provider_manager: ProviderManager,
        download_service: DownloadService,
    ) -> None:
        self._uow_factory = uow_factory
        self._resolver = resolver
        self._provider_manager = provider_manager
        self._download_service = download_service

    async def resolve_input(self, raw_input: str) -> ResolvedTarget:
        return await self._resolver.resolve(raw_input)

    async def ensure_target(self, resolved: ResolvedTarget) -> Target:
        now = datetime.now(UTC)
        async with self._uow_factory() as uow:
            existing = await uow.targets.get_by_identity(
                resolved.entity_type,
                resolved.telegram_user_id,
            )
            if existing is not None:
                existing.update_snapshot(username=resolved.username, title=resolved.title)
                saved = await uow.targets.save(existing)
                await uow.commit()
                return saved
            target = Target(
                id=None,
                entity_type=resolved.entity_type,
                telegram_user_id=resolved.telegram_user_id,
                username=resolved.username,
                title=resolved.title,
                last_story_id=None,
                last_story_date=None,
                last_check_at=None,
                status=TargetStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            created = await uow.targets.add(target)
            await uow.commit()
            return created

    async def fetch_stories(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> StoryMetadata:
        provider = await self._provider_manager.get_story_provider()
        if provider is None:
            msg = "No story provider available"
            raise LookupError(msg)
        return await provider.fetch(target, session_id, story_id=story_id)

    async def download_story(
        self,
        target: ResolvedTarget,
        session_id: int,
        story_id: int,
    ) -> DownloadResult:
        return await self._download_service.download_story(target, session_id, story_id)
