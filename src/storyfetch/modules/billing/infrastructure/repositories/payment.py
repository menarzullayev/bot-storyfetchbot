"""SQLAlchemy PaymentRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.billing.domain.payment import Payment, PaymentProvider, PaymentStatus
from storyfetch.modules.billing.infrastructure.models.payment import PaymentModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_payment_to_model,
    payment_to_domain,
    payment_to_model,
)


class SQLAlchemyPaymentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, payment_id: int) -> Payment | None:
        row = await self._session.get(PaymentModel, payment_id)
        return payment_to_domain(row) if row is not None else None

    async def get_by_external_reference(
        self,
        provider: PaymentProvider,
        external_reference: str,
    ) -> Payment | None:
        result = await self._session.execute(
            select(PaymentModel).where(
                PaymentModel.provider == provider,
                PaymentModel.external_reference == external_reference,
            )
        )
        row = result.scalar_one_or_none()
        return payment_to_domain(row) if row is not None else None

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: PaymentStatus | None = None,
    ) -> list[Payment]:
        stmt = select(PaymentModel).where(PaymentModel.user_id == user_id)
        if status is not None:
            stmt = stmt.where(PaymentModel.status == status)
        result = await self._session.execute(stmt)
        return [payment_to_domain(row) for row in result.scalars()]

    async def add(self, payment: Payment) -> Payment:
        require_new_entity(payment.id, "payment")
        row = await flush_new(self._session, payment_to_model(payment))
        await self._session.refresh(row)
        return payment_to_domain(row)

    async def save(self, payment: Payment) -> Payment:
        entity_id = require_existing_entity(payment.id, "payment")
        row = await require_row(self._session, PaymentModel, entity_id)
        apply_payment_to_model(payment, row)
        await self._session.flush()
        await self._session.refresh(row)
        return payment_to_domain(row)
