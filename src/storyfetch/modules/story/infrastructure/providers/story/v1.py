"""StoryProvider v1 — Kurigram-based story fetch/download (STORY-44/50..56)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.storage.infrastructure.temp import TempStorageManager
from storyfetch.modules.story.application.contracts.types import (
    DownloadResult,
    ProviderHealth,
    ProviderHealthStatus,
    StoryMediaItem,
    StoryMetadata,
)
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.modules.target.domain.target import TargetEntityType
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames

if TYPE_CHECKING:
    from pyrogram import Client
    from pyrogram.types import Story


class StoryProviderV1:
    """Kurigram story provider — user/public/private stories."""

    NAME = "story"
    VERSION = "1"

    def __init__(
        self,
        userbot_manager: UserbotManager,
        temp_storage: TempStorageManager,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._userbot_manager = userbot_manager
        self._temp_storage = temp_storage
        self._logger = logger or get_logger(
            "storyfetch.modules.story.infrastructure.providers.story"
        )

    @property
    def name(self) -> str:
        return self.NAME

    @property
    def version(self) -> str:
        return self.VERSION

    async def resolve(self, target: ResolvedTarget, session_id: int) -> ResolvedTarget:
        client = await self._get_client(session_id)
        chat = await client.get_chat(target.telegram_user_id)
        username = getattr(chat, "username", None) or target.username
        title = getattr(chat, "title", None) or getattr(chat, "first_name", None) or target.title
        entity_type = self._entity_type_from_chat(chat)
        return ResolvedTarget(
            telegram_user_id=target.telegram_user_id,
            username=username,
            title=title,
            entity_type=entity_type,
        )

    async def fetch(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> StoryMetadata:
        self._logger.info(
            event=EventNames.STORY_FETCH_STARTED,
            target_id=target.telegram_user_id,
            session_id=session_id,
            story_id=story_id,
        )
        try:
            client = await self._get_client(session_id)
            stories = await self._collect_stories(client, target.telegram_user_id)
            items = tuple(self._to_media_item(story) for story in stories)
            latest_id = max((item.story_id for item in items), default=None)
            metadata = StoryMetadata(
                target_telegram_user_id=target.telegram_user_id,
                stories=items,
                latest_story_id=latest_id,
            )
            self._logger.info(
                event=EventNames.STORY_FETCH_SUCCESS,
                target_id=target.telegram_user_id,
                story_count=len(items),
            )
            return metadata
        except Exception:
            self._logger.error(
                event=EventNames.STORY_FETCH_FAILED,
                target_id=target.telegram_user_id,
            )
            raise

    async def download(
        self,
        target: ResolvedTarget,
        session_id: int,
        story_id: int,
    ) -> DownloadResult:
        self._logger.info(
            event=EventNames.STORY_DOWNLOAD_STARTED,
            target_id=target.telegram_user_id,
            story_id=story_id,
        )
        try:
            client = await self._get_client(session_id)
            stories = await self._collect_stories(client, target.telegram_user_id)
            story = next((s for s in stories if int(s.id) == story_id), None)
            if story is None:
                msg = f"Story {story_id} not found for target {target.telegram_user_id}"
                raise LookupError(msg)
            if story.media is None:
                msg = f"Story {story_id} has no downloadable media"
                raise LookupError(msg)
            extension = self._extension_for_story(story)
            dest = self._temp_storage.allocate_path(story_id=story_id, extension=extension)
            # story.media passed as-is (pre-L3); verify against live kurigram before PR3.
            # shortcut: kurigram has no stubs for download_media, remove when it does
            path = await client.download_media(story.media, file_name=str(dest))  # type: ignore[call-overload]
            from pathlib import Path

            stored = self._temp_storage.register(
                Path(path) if path else dest,
                story_id=story_id,
            )
            result = DownloadResult(
                story_id=story_id,
                local_path=str(stored.path),
                media_type=self._media_type(story),
                size_bytes=stored.size_bytes,
                expires_at=stored.expires_at,
            )
            self._logger.info(
                event=EventNames.STORY_DOWNLOAD_SUCCESS,
                target_id=target.telegram_user_id,
                story_id=story_id,
                path=result.local_path,
            )
            return result
        except Exception:
            self._logger.error(
                event=EventNames.STORY_DOWNLOAD_FAILED,
                target_id=target.telegram_user_id,
                story_id=story_id,
            )
            raise

    def watch_capable(self) -> bool:
        return True

    async def validate(self) -> bool:
        return True

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(status=ProviderHealthStatus.HEALTHY)

    async def _get_client(self, session_id: int) -> Client:
        client = self._userbot_manager.get_client(session_id)
        if client is None:
            msg = f"Session {session_id} client is not loaded"
            raise RuntimeError(msg)
        if not client.is_connected:
            await self._userbot_manager.connect(session_id)
        # shortcut: kurigram ships no type stubs for Client, remove when it does
        return client  # type: ignore[return-value]

    async def _collect_stories(self, client: Client, chat_id: int) -> list[Story]:
        if not hasattr(client, "get_chat_stories"):
            msg = "Kurigram client does not support get_chat_stories"
            raise RuntimeError(msg)
        stories: list[Story] = []
        async for story in client.get_chat_stories(chat_id):
            stories.append(story)
        return stories

    def _to_media_item(self, story: Story) -> StoryMediaItem:
        media = story.media
        protected = bool(getattr(media, "has_protected_content", False)) if media else False
        return StoryMediaItem(
            story_id=int(story.id),
            media_type=self._media_type(story),
            file_id=getattr(media, "file_id", None) if media else None,
            file_unique_id=getattr(media, "file_unique_id", None) if media else None,
            duration=getattr(media, "duration", None) if media else None,
            width=getattr(media, "width", None) if media else None,
            height=getattr(media, "height", None) if media else None,
            is_protected=protected,
            caption=getattr(story, "caption", None),
            date=getattr(story, "date", None),
        )

    def _media_type(self, story: Story) -> str:
        media = story.media
        if media is None:
            return "unknown"
        return str(getattr(media, "media_type", media.__class__.__name__)).lower()

    def _extension_for_story(self, story: Story) -> str:
        media_type = self._media_type(story)
        if "video" in media_type:
            return ".mp4"
        if "photo" in media_type:
            return ".jpg"
        return ".bin"

    def _entity_type_from_chat(self, chat: object) -> TargetEntityType:
        chat_type = str(getattr(chat, "type", "")).lower()
        if "channel" in chat_type:
            return TargetEntityType.TELEGRAM_CHANNEL
        if "group" in chat_type or "supergroup" in chat_type:
            return TargetEntityType.TELEGRAM_CHAT
        return TargetEntityType.TELEGRAM_USER


def register_story_provider_v1(
    userbot_manager: UserbotManager,
    temp_storage: TempStorageManager,
) -> StoryProviderV1:
    """Factory for StoryProvider v1 registration (STORY-44)."""
    return StoryProviderV1(userbot_manager=userbot_manager, temp_storage=temp_storage)
