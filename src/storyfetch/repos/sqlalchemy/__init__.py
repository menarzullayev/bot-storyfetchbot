"""SQLAlchemy repository implementations."""

from storyfetch.repos.sqlalchemy.entitlement import SQLAlchemyEntitlementRepository
from storyfetch.repos.sqlalchemy.job import SQLAlchemyJobRepository
from storyfetch.repos.sqlalchemy.notification import SQLAlchemyNotificationRepository
from storyfetch.repos.sqlalchemy.payment import SQLAlchemyPaymentRepository
from storyfetch.repos.sqlalchemy.provider_registry import SQLAlchemyProviderRegistryRepository
from storyfetch.repos.sqlalchemy.session import SQLAlchemySessionRepository
from storyfetch.repos.sqlalchemy.subscription import SQLAlchemySubscriptionRepository
from storyfetch.repos.sqlalchemy.target import SQLAlchemyTargetRepository
from storyfetch.repos.sqlalchemy.user import SQLAlchemyUserRepository
from storyfetch.repos.sqlalchemy.watch import SQLAlchemyWatchRepository

__all__ = [
    "SQLAlchemyEntitlementRepository",
    "SQLAlchemyJobRepository",
    "SQLAlchemyNotificationRepository",
    "SQLAlchemyPaymentRepository",
    "SQLAlchemyProviderRegistryRepository",
    "SQLAlchemySessionRepository",
    "SQLAlchemySubscriptionRepository",
    "SQLAlchemyTargetRepository",
    "SQLAlchemyUserRepository",
    "SQLAlchemyWatchRepository",
]
