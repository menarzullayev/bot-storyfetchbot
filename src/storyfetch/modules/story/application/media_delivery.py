"""Media delivery service — temp storage to Telegram (STORY-121)."""

from __future__ import annotations

from pathlib import Path

from aiogram.types import InputMediaDocument, InputMediaPhoto, InputMediaVideo

from storyfetch.modules.notification.application.contracts.notifier import TelegramNotifierProtocol
from storyfetch.modules.notification.application.contracts.types import (
    DeliveryMediaItem,
    DeliveryResult,
)
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class MediaDeliveryService:
    """Delivers downloaded media files to Telegram chats."""

    def __init__(
        self,
        notifier: TelegramNotifierProtocol,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._notifier = notifier
        self._logger = logger or get_logger("storyfetch.notifications.media")

    async def deliver(self, chat_id: int, item: DeliveryMediaItem) -> DeliveryResult:
        self._logger.info(
            event=EventNames.MEDIA_DELIVERY_STARTED,
            chat_id=chat_id,
            media_type=item.media_type,
            path=item.local_path,
        )
        try:
            message_ids = await self._deliver_single(chat_id, item)
            result = DeliveryResult(
                chat_id=chat_id,
                message_ids=message_ids,
                media_type=item.media_type,
            )
            self._logger.info(
                event=EventNames.MEDIA_DELIVERY_COMPLETED,
                chat_id=chat_id,
                message_ids=list(message_ids),
                media_type=item.media_type,
            )
            return result
        except Exception:
            self._logger.error(
                event=EventNames.MEDIA_DELIVERY_FAILED,
                chat_id=chat_id,
                media_type=item.media_type,
                path=item.local_path,
            )
            raise

    async def deliver_many(self, chat_id: int, items: list[DeliveryMediaItem]) -> DeliveryResult:
        if not items:
            msg = "At least one media item is required"
            raise ValueError(msg)
        if len(items) == 1:
            return await self.deliver(chat_id, items[0])

        self._logger.info(
            event=EventNames.MEDIA_DELIVERY_STARTED,
            chat_id=chat_id,
            media_type="media_group",
            item_count=len(items),
        )
        try:
            media = [self._to_input_media(item) for item in items]
            messages = await self._notifier.send_media_group(chat_id, media)
            result = DeliveryResult(
                chat_id=chat_id,
                message_ids=tuple(message.message_id for message in messages),
                media_type="media_group",
            )
            self._logger.info(
                event=EventNames.MEDIA_DELIVERY_COMPLETED,
                chat_id=chat_id,
                message_ids=list(result.message_ids),
                media_type="media_group",
            )
            return result
        except Exception:
            self._logger.error(
                event=EventNames.MEDIA_DELIVERY_FAILED,
                chat_id=chat_id,
                media_type="media_group",
                item_count=len(items),
            )
            raise

    async def _deliver_single(self, chat_id: int, item: DeliveryMediaItem) -> tuple[int, ...]:
        media_type = item.media_type.lower()
        path = str(Path(item.local_path))
        if "photo" in media_type:
            message = await self._notifier.send_photo(
                chat_id,
                path,
                caption=item.caption,
            )
            return (message.message_id,)
        if "video" in media_type:
            message = await self._notifier.send_video(
                chat_id,
                path,
                caption=item.caption,
            )
            return (message.message_id,)
        message = await self._notifier.send_document(
            chat_id,
            path,
            caption=item.caption,
        )
        return (message.message_id,)

    def _to_input_media(
        self,
        item: DeliveryMediaItem,
    ) -> InputMediaPhoto | InputMediaVideo | InputMediaDocument:
        path = str(Path(item.local_path))
        media_type = item.media_type.lower()
        if "photo" in media_type:
            return InputMediaPhoto(media=path, caption=item.caption)
        if "video" in media_type:
            return InputMediaVideo(media=path, caption=item.caption)
        return InputMediaDocument(media=path, caption=item.caption)
