"""Unit of Work — transaction boundary for repositories (STORY-7, ADR-052)."""

from __future__ import annotations

from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from storyfetch.modules.account.application.contracts.user import UserRepository
from storyfetch.modules.account.infrastructure.repositories.user import SQLAlchemyUserRepository
from storyfetch.modules.billing.application.contracts.entitlement import EntitlementRepository
from storyfetch.modules.billing.application.contracts.payment import PaymentRepository
from storyfetch.modules.billing.application.contracts.subscription import SubscriptionRepository
from storyfetch.modules.billing.infrastructure.repositories.entitlement import (
    SQLAlchemyEntitlementRepository,
)
from storyfetch.modules.billing.infrastructure.repositories.payment import (
    SQLAlchemyPaymentRepository,
)
from storyfetch.modules.billing.infrastructure.repositories.subscription import (
    SQLAlchemySubscriptionRepository,
)
from storyfetch.modules.channel_gate.application.contracts.channel_gate import (
    ChannelGateRepository,
    RuntimeSettingRepository,
)
from storyfetch.modules.channel_gate.infrastructure.repositories.channel_gate import (
    SQLAlchemyChannelGateRepository,
    SQLAlchemyRuntimeSettingRepository,
)
from storyfetch.modules.jobs.application.contracts.job import JobRepository
from storyfetch.modules.jobs.infrastructure.repositories.job import SQLAlchemyJobRepository
from storyfetch.modules.notification.application.contracts.notification import (
    NotificationRepository,
)
from storyfetch.modules.notification.infrastructure.repositories.notification import (
    SQLAlchemyNotificationRepository,
)
from storyfetch.modules.session.application.contracts.session import SessionRepository
from storyfetch.modules.session.application.contracts.session_metrics import (
    SessionMetricsRepository,
)
from storyfetch.modules.session.infrastructure.repositories.session import (
    SQLAlchemySessionRepository,
)
from storyfetch.modules.session.infrastructure.repositories.session_metrics import (
    SQLAlchemySessionMetricsRepository,
)
from storyfetch.modules.story.application.contracts.provider_registry import (
    ProviderRegistryRepository,
)
from storyfetch.modules.story.infrastructure.repositories.provider_registry import (
    SQLAlchemyProviderRegistryRepository,
)
from storyfetch.modules.target.application.contracts.target import TargetRepository
from storyfetch.modules.target.infrastructure.repositories.target import SQLAlchemyTargetRepository
from storyfetch.modules.watch.application.contracts.watch import WatchRepository
from storyfetch.modules.watch.infrastructure.repositories.watch import SQLAlchemyWatchRepository


class UnitOfWork:
    """Async context manager — repositories share one session; only UOW commits."""

    channel_gates: ChannelGateRepository
    runtime_settings: RuntimeSettingRepository
    users: UserRepository
    sessions: SessionRepository
    targets: TargetRepository
    watches: WatchRepository
    jobs: JobRepository
    payments: PaymentRepository
    subscriptions: SubscriptionRepository
    entitlements: EntitlementRepository
    notifications: NotificationRepository
    provider_registry: ProviderRegistryRepository
    session_metrics: SessionMetricsRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> UnitOfWork:
        self._session = self._session_factory()
        session = self._session
        self.channel_gates = SQLAlchemyChannelGateRepository(session)
        self.runtime_settings = SQLAlchemyRuntimeSettingRepository(session)
        self.users = SQLAlchemyUserRepository(session)
        self.sessions = SQLAlchemySessionRepository(session)
        self.targets = SQLAlchemyTargetRepository(session)
        self.watches = SQLAlchemyWatchRepository(session)
        self.jobs = SQLAlchemyJobRepository(session)
        self.payments = SQLAlchemyPaymentRepository(session)
        self.subscriptions = SQLAlchemySubscriptionRepository(session)
        self.entitlements = SQLAlchemyEntitlementRepository(session)
        self.notifications = SQLAlchemyNotificationRepository(session)
        self.provider_registry = SQLAlchemyProviderRegistryRepository(session)
        self.session_metrics = SQLAlchemySessionMetricsRepository(session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        if exc_type is not None:
            await self._session.rollback()
        await self._session.close()
        self._session = None

    async def commit(self) -> None:
        if self._session is None:
            msg = "UnitOfWork is not active"
            raise RuntimeError(msg)
        await self._session.commit()

    async def rollback(self) -> None:
        if self._session is None:
            msg = "UnitOfWork is not active"
            raise RuntimeError(msg)
        await self._session.rollback()
