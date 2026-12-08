"""Download service — orchestrates provider download + temp storage (STORY-52..54)."""

from __future__ import annotations

from collections.abc import Callable

from storyfetch.modules.story.application.contracts.types import DownloadResult
from storyfetch.modules.story.application.provider_manager import ProviderManager
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.shared.db.uow import UnitOfWork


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
