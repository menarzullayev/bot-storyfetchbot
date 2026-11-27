"""Domain entities and value objects — pure Python, no ORM imports."""

from storyfetch.domain.entitlement import Entitlement
from storyfetch.domain.job import Job, JobQueue, JobStatus, JobStatusTransitionError
from storyfetch.domain.notification import (
    Notification,
    NotificationStatus,
    NotificationStatusTransitionError,
)
from storyfetch.domain.payment import (
    Payment,
    PaymentProvider,
    PaymentStatus,
    PaymentStatusTransitionError,
)
from storyfetch.domain.provider_registry import ProviderRegistry
from storyfetch.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
    SessionStatusTransitionError,
    SessionValidationError,
)
from storyfetch.domain.subscription import (
    Subscription,
    SubscriptionStatus,
    SubscriptionStatusTransitionError,
)
from storyfetch.domain.target import (
    Target,
    TargetEntityType,
    TargetStatus,
    TargetStatusTransitionError,
)
from storyfetch.domain.user import User, UserStatus, UserStatusTransitionError
from storyfetch.domain.watch import Watch, WatchStatus, WatchStatusTransitionError

__all__ = [
    "Entitlement",
    "Job",
    "JobQueue",
    "JobStatus",
    "JobStatusTransitionError",
    "Notification",
    "NotificationStatus",
    "NotificationStatusTransitionError",
    "Payment",
    "PaymentProvider",
    "PaymentStatus",
    "PaymentStatusTransitionError",
    "ProviderRegistry",
    "Session",
    "SessionOwnerType",
    "SessionRiskTier",
    "SessionStatus",
    "SessionStatusTransitionError",
    "SessionValidationError",
    "Subscription",
    "SubscriptionStatus",
    "SubscriptionStatusTransitionError",
    "Target",
    "TargetEntityType",
    "TargetStatus",
    "TargetStatusTransitionError",
    "User",
    "UserStatus",
    "UserStatusTransitionError",
    "Watch",
    "WatchStatus",
    "WatchStatusTransitionError",
]
