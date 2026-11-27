"""Download service — orchestrates provider download + temp storage (STORY-52..54)."""

from __future__ import annotations

from collections.abc import Callable

from storyfetch.contracts.providers.types import DownloadResult
from storyfetch.contracts.resolvers.types import ResolvedTarget
from storyfetch.db.uow import UnitOfWork
from storyfetch.services.provider_manager import ProviderManager


class DownloadService:
    """Downloads story media via provider into temporary storage."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        provider_manager: ProviderManager,
    ) -> None:
        self._uow_factory = uow_factory
        self._provider_manager = provider_manager

    async def download_story(
        self,
        target: ResolvedTarget,
        session_id: int,
        story_id: int,
    ) -> DownloadResult:
        del self._uow_factory
        provider = await self._provider_manager.get_story_provider()
        if provider is None:
            msg = "No story provider available"
            raise LookupError(msg)
        return await provider.download(target, session_id, story_id)
