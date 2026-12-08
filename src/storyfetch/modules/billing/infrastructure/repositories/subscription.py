"""SQLAlchemy SubscriptionRepository."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.billing.domain.subscription import Subscription, SubscriptionStatus
from storyfetch.modules.billing.infrastructure.models.subscription import SubscriptionModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_subscription_to_model,
    subscription_to_domain,
    subscription_to_model,
)


class SQLAlchemySubscriptionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, subscription_id: int) -> Subscription | None:
        row = await self._session.get(SubscriptionModel, subscription_id)
        return subscription_to_domain(row) if row is not None else None

    async def get_active_subscription(
        self,
        user_id: int,
        *,
        at: datetime | None = None,
    ) -> Subscription | None:
        moment = at or datetime.now(UTC)
        result = await self._session.execute(
            select(SubscriptionModel)
            .where(
                SubscriptionModel.user_id == user_id,
                SubscriptionModel.status == SubscriptionStatus.ACTIVE,
                SubscriptionModel.started_at <= moment,
                SubscriptionModel.expires_at > moment,
            )
            .order_by(SubscriptionModel.expires_at.desc())
            .limit(1)
        )
        row = result.scalar_one_or_none()
        return subscription_to_domain(row) if row is not None else None

    async def list_by_user(self, user_id: int) -> list[Subscription]:
        result = await self._session.execute(
            select(SubscriptionModel)
            .where(SubscriptionModel.user_id == user_id)
            .order_by(SubscriptionModel.started_at.desc())
        )
        return [subscription_to_domain(row) for row in result.scalars()]

    async def list_expiring_before(
        self,
        before: datetime,
        *,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
    ) -> list[Subscription]:
        result = await self._session.execute(
            select(SubscriptionModel).where(
                SubscriptionModel.status == status,
                SubscriptionModel.expires_at <= before,
            )
        )
        return [subscription_to_domain(row) for row in result.scalars()]

    async def add(self, subscription: Subscription) -> Subscription:
        require_new_entity(subscription.id, "subscription")
        row = await flush_new(self._session, subscription_to_model(subscription))
        await self._session.refresh(row)
        return subscription_to_domain(row)

    async def save(self, subscription: Subscription) -> Subscription:
        entity_id = require_existing_entity(subscription.id, "subscription")
        row = await require_row(self._session, SubscriptionModel, entity_id)
        apply_subscription_to_model(subscription, row)
        await self._session.flush()
        await self._session.refresh(row)
        return subscription_to_domain(row)
