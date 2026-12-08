"""Media provider contract (STORY-40, ADR-005/016)."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.story.application.contracts.types import (
    DownloadResult,
    ProviderHealth,
    StoryMetadata,
)
from storyfetch.modules.target.application.contracts.types import ResolvedTarget


class MediaProvider(Protocol):
    """Plugin-based media provider — versioned implementations."""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    async def resolve(self, target: ResolvedTarget, session_id: int) -> ResolvedTarget: ...

    async def fetch(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> StoryMetadata: ...

    async def download(
        self,
        target: ResolvedTarget,
        session_id: int,
        story_id: int,
    ) -> DownloadResult: ...

    def watch_capable(self) -> bool: ...

    async def validate(self) -> bool: ...

    async def health_check(self) -> ProviderHealth: ...
