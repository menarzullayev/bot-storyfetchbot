"""Protocol and abstract contracts."""

from storyfetch.contracts.repositories import (
    EntitlementRepository,
    JobRepository,
    NotificationRepository,
    PaymentRepository,
    ProviderRegistryRepository,
    SessionRepository,
    SubscriptionRepository,
    TargetRepository,
    UserRepository,
    WatchRepository,
)

__all__ = [
    "EntitlementRepository",
    "JobRepository",
    "NotificationRepository",
    "PaymentRepository",
    "ProviderRegistryRepository",
    "SessionRepository",
    "SubscriptionRepository",
    "TargetRepository",
    "UserRepository",
    "WatchRepository",
]
