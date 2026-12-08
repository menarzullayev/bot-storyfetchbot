"""Import all ORM models — side effect registers tables on Base.metadata for Alembic."""

from storyfetch.db.models.channel_gate import ChannelGateModel, RuntimeSettingModel
from storyfetch.db.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
    EmojiUiKeyAltModel,
)
from storyfetch.db.models.entitlement import EntitlementModel
from storyfetch.db.models.job import JobModel
from storyfetch.db.models.notification import NotificationModel
from storyfetch.db.models.payment import PaymentModel
from storyfetch.db.models.provider_registry import ProviderRegistryModel
from storyfetch.db.models.session_metrics import SessionMetricsModel
from storyfetch.db.models.subscription import SubscriptionModel
from storyfetch.db.models.target import TargetModel
from storyfetch.db.models.user import UserModel
from storyfetch.db.models.watch import WatchModel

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
