"""Notification repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.notification.domain.notification import Notification, NotificationStatus


class NotificationRepository(Protocol):
    async def get_by_id(self, notification_id: int) -> Notification | None: ...

    async def list_pending(self, *, limit: int = 100) -> list[Notification]: ...

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: NotificationStatus | None = None,
    ) -> list[Notification]: ...

    async def add(self, notification: Notification) -> Notification: ...

    async def save(self, notification: Notification) -> Notification: ...
