"""Repository implementations — STORY-7."""

from storyfetch.repos.exceptions import EntityNotFoundError, InvalidEntityError, RepositoryError
from storyfetch.repos.sqlalchemy import (
    SQLAlchemyEntitlementRepository,
    SQLAlchemyJobRepository,
    SQLAlchemyNotificationRepository,
    SQLAlchemyPaymentRepository,
    SQLAlchemyProviderRegistryRepository,
    SQLAlchemySessionRepository,
    SQLAlchemySubscriptionRepository,
    SQLAlchemyTargetRepository,
    SQLAlchemyUserRepository,
    SQLAlchemyWatchRepository,
)

__all__ = [
    "EntityNotFoundError",
    "InvalidEntityError",
    "RepositoryError",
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
