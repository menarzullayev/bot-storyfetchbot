"""Repository contracts — business-oriented persistence interfaces."""

from storyfetch.contracts.repositories.entitlement import EntitlementRepository
from storyfetch.contracts.repositories.job import JobRepository
from storyfetch.contracts.repositories.notification import NotificationRepository
from storyfetch.contracts.repositories.payment import PaymentRepository
from storyfetch.contracts.repositories.provider_registry import ProviderRegistryRepository
from storyfetch.contracts.repositories.session import SessionRepository
from storyfetch.contracts.repositories.subscription import SubscriptionRepository
from storyfetch.contracts.repositories.target import TargetRepository
from storyfetch.contracts.repositories.user import UserRepository
from storyfetch.contracts.repositories.watch import WatchRepository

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
