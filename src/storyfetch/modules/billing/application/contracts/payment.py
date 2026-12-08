"""Payment repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.billing.domain.payment import Payment, PaymentProvider, PaymentStatus


class PaymentRepository(Protocol):
    async def get_by_id(self, payment_id: int) -> Payment | None: ...

    async def get_by_external_reference(
        self,
        provider: PaymentProvider,
        external_reference: str,
    ) -> Payment | None: ...

    async def list_by_user(
        self,
        user_id: int,
        *,
        status: PaymentStatus | None = None,
    ) -> list[Payment]: ...

    async def add(self, payment: Payment) -> Payment: ...

    async def save(self, payment: Payment) -> Payment: ...
