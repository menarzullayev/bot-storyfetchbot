"""Notification dispatcher — orchestrates download and Telegram delivery (STORY-124)."""

from __future__ import annotations

from collections.abc import Callable

from storyfetch.modules.notification.application.contracts.types import (
    DeliveryMediaItem,
    NotificationType,
    parse_watch_story_payload,
)
from storyfetch.modules.notification.application.delivery_tracking import DeliveryTracking
from storyfetch.modules.notification.domain.notification import NotificationStatus
from storyfetch.modules.session.application.session_selection import SessionSelectionService
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability
from storyfetch.modules.story.application.media_delivery import MediaDeliveryService
from storyfetch.modules.story.application.story import StoryService
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class NotificationDispatcher:
    """Dispatches pending notifications — download story media then deliver via bot."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        story_service: StoryService,
        media_delivery: MediaDeliveryService,
        delivery_tracking: DeliveryTracking,
        session_selection: SessionSelectionService,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._story_service = story_service
        self._media_delivery = media_delivery
        self._delivery_tracking = delivery_tracking
        self._session_selection = session_selection
        self._logger = logger or get_logger("storyfetch.notifications.dispatcher")

    async def dispatch(self, notification_id: int) -> None:
        self._logger.info(
            event=EventNames.NOTIFICATION_DISPATCH_STARTED,
            notification_id=notification_id,
        )
        try:
            async with self._uow_factory() as uow:
                notification = await uow.notifications.get_by_id(notification_id)
                if notification is None:
                    msg = f"Notification {notification_id} not found"
                    raise LookupError(msg)
                if notification.status != NotificationStatus.PENDING:
                    self._logger.info(
                        event=EventNames.NOTIFICATION_DISPATCH_COMPLETED,
                        notification_id=notification_id,
                        skipped=True,
                        status=notification.status.value,
                    )
                    return

            if notification.type == NotificationType.WATCH_STORY:
                await self._dispatch_watch_story(notification_id, notification.payload)
            else:
                msg = f"Unsupported notification type: {notification.type}"
                raise ValueError(msg)

            await self._delivery_tracking.mark_sent(notification_id)
            self._logger.info(
                event=EventNames.NOTIFICATION_DISPATCH_COMPLETED,
                notification_id=notification_id,
            )
        except Exception:
            self._logger.error(
                event=EventNames.NOTIFICATION_DISPATCH_FAILED,
                notification_id=notification_id,
            )
            raise

    async def _dispatch_watch_story(
        self,
        notification_id: int,
        payload: dict[str, object],
    ) -> None:
        parsed = parse_watch_story_payload(payload)
        async with self._uow_factory() as uow:
            watch = await uow.watches.get_by_id(parsed.watch_id)
            if watch is None:
                msg = f"Watch {parsed.watch_id} not found"
                raise LookupError(msg)
            user = await uow.users.get_by_id(watch.user_id)
            if user is None:
                msg = f"User {watch.user_id} not found"
                raise LookupError(msg)
            target = await uow.targets.get_by_id(parsed.target_id)
            if target is None:
                msg = f"Target {parsed.target_id} not found"
                raise LookupError(msg)

        scored = await self._session_selection.select_for_capability(
            SessionCapability.DOWNLOAD,
            owner_user_id=user.id,
        )
        if scored is None:
            scored = await self._session_selection.select_for_capability(SessionCapability.DOWNLOAD)
        if scored is None or scored.session.id is None:
            msg = "No active session available for story download"
            raise RuntimeError(msg)

        resolved = ResolvedTarget(
            telegram_user_id=target.telegram_user_id,
            username=target.username,
            title=target.title,
            entity_type=target.entity_type,
        )
        download = await self._story_service.download_story(
            resolved,
            scored.session.id,
            parsed.story_id,
        )
        caption = target.username or target.title
        media_item = DeliveryMediaItem(
            local_path=download.local_path,
            media_type=download.media_type,
            caption=caption,
        )
        await self._media_delivery.deliver(user.telegram_user_id, media_item)

        async with self._uow_factory() as uow:
            watch = await uow.watches.get_by_id(parsed.watch_id)
            if watch is None:
                msg = f"Watch {parsed.watch_id} not found"
                raise LookupError(msg)
            watch.update_delivery(parsed.story_id)
            await uow.watches.save(watch)
            await uow.commit()
