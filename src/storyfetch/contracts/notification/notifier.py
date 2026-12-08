"""Telegram notifier contract — aiogram v3 adapter boundary (STORY-121)."""

from __future__ import annotations

from typing import Protocol

from aiogram.types import (
    ForceReply,
    InlineKeyboardMarkup,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

ReplyMarkup = InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply


class TelegramNotifierProtocol(Protocol):
    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        disable_notification: bool = False,
        reply_markup: ReplyMarkup | None = None,
    ) -> Message: ...

    async def send_photo(
        self,
        chat_id: int,
        photo_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message: ...

    async def send_video(
        self,
        chat_id: int,
        video_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message: ...

    async def send_document(
        self,
        chat_id: int,
        document_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message: ...

    async def send_media_group(
        self,
        chat_id: int,
        media: list[InputMediaPhoto | InputMediaVideo | InputMediaDocument],
        *,
        disable_notification: bool = False,
    ) -> list[Message]: ...
