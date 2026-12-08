"""TelegramNotifier — aiogram v3 delivery adapter (STORY-121)."""

from __future__ import annotations

from aiogram import Bot
from aiogram.types import (
    FSInputFile,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
)
from aiogram.types.media_union import MediaUnion

from storyfetch.contracts.notification.notifier import ReplyMarkup


class TelegramNotifier:
    """Thin wrapper over aiogram Bot for outbound media delivery."""

    def __init__(self, bot: Bot) -> None:
        self._bot = bot

    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        disable_notification: bool = False,
        reply_markup: ReplyMarkup | None = None,
    ) -> Message:
        return await self._bot.send_message(
            chat_id,
            text,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
        )

    async def send_photo(
        self,
        chat_id: int,
        photo_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        return await self._bot.send_photo(
            chat_id,
            FSInputFile(photo_path),
            caption=caption,
            disable_notification=disable_notification,
        )

    async def send_video(
        self,
        chat_id: int,
        video_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        return await self._bot.send_video(
            chat_id,
            FSInputFile(video_path),
            caption=caption,
            disable_notification=disable_notification,
        )

    async def send_document(
        self,
        chat_id: int,
        document_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        return await self._bot.send_document(
            chat_id,
            FSInputFile(document_path),
            caption=caption,
            disable_notification=disable_notification,
        )

    async def send_media_group(
        self,
        chat_id: int,
        media: list[InputMediaPhoto | InputMediaVideo | InputMediaDocument],
        *,
        disable_notification: bool = False,
    ) -> list[Message]:
        wide: list[MediaUnion] = list(media)
        return await self._bot.send_media_group(
            chat_id,
            wide,
            disable_notification=disable_notification,
        )
