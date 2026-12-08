"""SQLAlchemy NotificationRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.notification.domain.notification import Notification, NotificationStatus
from storyfetch.modules.notification.infrastructure.models.notification import NotificationModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_notification_to_model,
    notification_to_domain,
    notification_to_model,
)


class SQLAlchemyNotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, notification_id: int) -> Notification | None:
        row = await self._session.get(NotificationModel, notification_id)
        return notification_to_domain(row) if row is not None else None

    async def list_pending(self, *, limit: int = 100) -> list[Notification]:
        result = await self._session.execute(
            select(NotificationModel)
            .where(NotificationModel.status == NotificationStatus.PENDING)
            .order_by(NotificationModel.created_at)
            .limit(limit)
        )
        return [notification_to_domain(row) for row in result.scalars()]

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: NotificationStatus | None = None,
    ) -> list[Notification]:
        stmt = select(NotificationModel).where(NotificationModel.user_id == user_id)
        if status is not None:
            stmt = stmt.where(NotificationModel.status == status)
        result = await self._session.execute(stmt)
        return [notification_to_domain(row) for row in result.scalars()]

    async def add(self, notification: Notification) -> Notification:
        require_new_entity(notification.id, "notification")
        row = await flush_new(self._session, notification_to_model(notification))
        await self._session.refresh(row)
        return notification_to_domain(row)

    async def save(self, notification: Notification) -> Notification:
        entity_id = require_existing_entity(notification.id, "notification")
        row = await require_row(self._session, NotificationModel, entity_id)
        apply_notification_to_model(notification, row)
        await self._session.flush()
        await self._session.refresh(row)
        return notification_to_domain(row)
