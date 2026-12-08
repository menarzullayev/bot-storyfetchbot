"""Unit of Work — transaction boundary for repositories (STORY-7, ADR-052)."""

from __future__ import annotations

from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from storyfetch.contracts.repositories.channel_gate import (
    ChannelGateRepository,
    RuntimeSettingRepository,
)
from storyfetch.contracts.repositories.entitlement import EntitlementRepository
from storyfetch.contracts.repositories.job import JobRepository
from storyfetch.contracts.repositories.notification import NotificationRepository
from storyfetch.contracts.repositories.payment import PaymentRepository
from storyfetch.contracts.repositories.provider_registry import ProviderRegistryRepository
from storyfetch.contracts.repositories.session import SessionRepository
from storyfetch.contracts.repositories.session_metrics import SessionMetricsRepository
from storyfetch.contracts.repositories.subscription import SubscriptionRepository
from storyfetch.contracts.repositories.target import TargetRepository
from storyfetch.contracts.repositories.user import UserRepository
from storyfetch.contracts.repositories.watch import WatchRepository
from storyfetch.repos.sqlalchemy.channel_gate import (
    SQLAlchemyChannelGateRepository,
    SQLAlchemyRuntimeSettingRepository,
)
from storyfetch.repos.sqlalchemy.entitlement import SQLAlchemyEntitlementRepository
from storyfetch.repos.sqlalchemy.job import SQLAlchemyJobRepository
from storyfetch.repos.sqlalchemy.notification import SQLAlchemyNotificationRepository
from storyfetch.repos.sqlalchemy.payment import SQLAlchemyPaymentRepository
from storyfetch.repos.sqlalchemy.provider_registry import SQLAlchemyProviderRegistryRepository
from storyfetch.repos.sqlalchemy.session import SQLAlchemySessionRepository
from storyfetch.repos.sqlalchemy.session_metrics import SQLAlchemySessionMetricsRepository
from storyfetch.repos.sqlalchemy.subscription import SQLAlchemySubscriptionRepository
from storyfetch.repos.sqlalchemy.target import SQLAlchemyTargetRepository
from storyfetch.repos.sqlalchemy.user import SQLAlchemyUserRepository
from storyfetch.repos.sqlalchemy.watch import SQLAlchemyWatchRepository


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
