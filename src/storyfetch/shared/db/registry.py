"""Import all ORM models — side effect registers tables on Base.metadata for Alembic."""

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.billing.infrastructure.models.entitlement import EntitlementModel
from storyfetch.modules.billing.infrastructure.models.payment import PaymentModel
from storyfetch.modules.billing.infrastructure.models.subscription import SubscriptionModel
from storyfetch.modules.channel_gate.infrastructure.models.channel_gate import (
    ChannelGateModel,
    RuntimeSettingModel,
)
from storyfetch.modules.emoji.infrastructure.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
    EmojiUiKeyAltModel,
)
from storyfetch.modules.jobs.infrastructure.models.job import JobModel
from storyfetch.modules.notification.infrastructure.models.notification import NotificationModel
from storyfetch.modules.session.infrastructure.models.session_metrics import SessionMetricsModel
from storyfetch.modules.story.infrastructure.models.provider_registry import ProviderRegistryModel
from storyfetch.modules.target.infrastructure.models.target import TargetModel
from storyfetch.modules.watch.infrastructure.models.watch import WatchModel

__all__ = [
    "ChannelGateModel",
    "EmojiAltDefaultIndexModel",
    "EmojiAltIdModel",
    "EmojiUiKeyAltModel",
    "EntitlementModel",
    "JobModel",
    "NotificationModel",
    "PaymentModel",
    "ProviderRegistryModel",
    "RuntimeSettingModel",
    "SessionMetricsModel",
    "SubscriptionModel",
    "TargetModel",
    "UserModel",
    "WatchModel",
]
