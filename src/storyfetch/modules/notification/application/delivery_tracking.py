"""Delivery tracking — notification status via repos/UOW (STORY-123)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.notification.domain.notification import Notification, NotificationStatus
from storyfetch.shared.db.uow import UnitOfWork


class DeliveryTracking:
    """Persists notification delivery state transitions."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def get_by_id(self, notification_id: int) -> Notification | None:
        async with self._uow_factory() as uow:
            return await uow.notifications.get_by_id(notification_id)

    async def create_pending(
        self,
        *,
        user_id: int,
        notification_type: str,
        payload: dict[str, object],
    ) -> Notification:
        now = datetime.now(UTC)
        notification = Notification(
            id=None,
            user_id=user_id,
            type=notification_type,
            payload=payload,
            status=NotificationStatus.PENDING,
            sent_at=None,
            created_at=now,
            updated_at=now,
        )
        async with self._uow_factory() as uow:
            created = await uow.notifications.add(notification)
            await uow.commit()
            return created

    async def mark_sent(self, notification_id: int) -> Notification:
        async with self._uow_factory() as uow:
            notification = await uow.notifications.get_by_id(notification_id)
            if notification is None:
                msg = f"Notification {notification_id} not found"
                raise LookupError(msg)
            notification.mark_sent()
            saved = await uow.notifications.save(notification)
            await uow.commit()
            return saved

    async def mark_failed(self, notification_id: int) -> Notification:
        async with self._uow_factory() as uow:
            notification = await uow.notifications.get_by_id(notification_id)
            if notification is None:
                msg = f"Notification {notification_id} not found"
                raise LookupError(msg)
            if notification.status == NotificationStatus.PENDING:
                notification.mark_failed()
                saved = await uow.notifications.save(notification)
                await uow.commit()
                return saved
            return notification
