"""Application service registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from storyfetch.modules.account.application.account import AccountService
from storyfetch.modules.account.application.login import LoginService
from storyfetch.modules.account.application.login_state import LoginStateStore
from storyfetch.modules.account.application.logout import LogoutService
from storyfetch.modules.account.application.user_bootstrap import UserBootstrapService
from storyfetch.modules.account.infrastructure.userbot.factory import KurigramClientFactory
from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.channel_gate.application.channel_gate import ChannelGateService
from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.notification.application.delivery_retry import DeliveryRetryService
from storyfetch.modules.notification.application.delivery_tracking import DeliveryTracking
from storyfetch.modules.notification.application.notification_dispatcher import (
    NotificationDispatcher,
)
from storyfetch.modules.notification.application.notification_scheduling import (
    NotificationSchedulingService,
)
from storyfetch.modules.session.application.session_registry import SessionRegistryService
from storyfetch.modules.session.application.session_restore import SessionRestoreService
from storyfetch.modules.session.application.session_scheduler import SessionSchedulerService
from storyfetch.modules.session.application.session_selection import SessionSelectionService
from storyfetch.modules.session.application.session_validation import SessionValidationService
from storyfetch.modules.session.application.sessions_screen import SessionsScreenService
from storyfetch.modules.session.infrastructure.cooldown import CooldownManager
from storyfetch.modules.session.infrastructure.manager import SessionStorageManager
from storyfetch.modules.storage.application.cleanup import CleanupService
from storyfetch.modules.storage.application.lifecycle import LifecycleManager
from storyfetch.modules.storage.application.retention import RetentionService
from storyfetch.modules.storage.infrastructure.temp import TempStorageManager
from storyfetch.modules.story.application.download import DownloadService
from storyfetch.modules.story.application.media_delivery import MediaDeliveryService
from storyfetch.modules.story.application.provider_manager import ProviderManager
from storyfetch.modules.story.application.provider_registry import ProviderRegistryService
from storyfetch.modules.story.application.story import StoryService
from storyfetch.modules.story.application.story_detection import StoryDetectionService
from storyfetch.modules.story.infrastructure.providers.registry import ProviderRegistry
from storyfetch.modules.target.application.universal_resolver import UniversalResolverService
from storyfetch.modules.watch.application.polling import PollingService
from storyfetch.modules.watch.application.watch import WatchService
from storyfetch.runtime.workers.runner import WorkerRunner

if TYPE_CHECKING:
    from storyfetch.modules.notification.infrastructure.telegram_notifier import TelegramNotifier


@dataclass(slots=True)
class Services:
    channel_gate: ChannelGateService
    account: AccountService
    user_bootstrap: UserBootstrapService
    login: LoginService
    logout: LogoutService
    session_restore: SessionRestoreService
    session_validation: SessionValidationService
    session_storage: SessionStorageManager
    userbot_manager: UserbotManager
    userbot_factory: KurigramClientFactory
    login_state: LoginStateStore
    universal_resolver: UniversalResolverService
    provider_registry: ProviderRegistryService
    provider_manager: ProviderManager
    runtime_provider_registry: ProviderRegistry
    temp_storage: TempStorageManager
    cleanup: CleanupService
    retention: RetentionService
    lifecycle: LifecycleManager
    download: DownloadService
    story: StoryService
    queue: JobQueueService
    session_registry: SessionRegistryService
    sessions_screen: SessionsScreenService
    session_selection: SessionSelectionService
    session_scheduler: SessionSchedulerService
    cooldown_manager: CooldownManager
    watch: WatchService
    polling: PollingService
    story_detection: StoryDetectionService
    notification_scheduling: NotificationSchedulingService
    delivery_tracking: DeliveryTracking
    delivery_retry: DeliveryRetryService
    media_delivery: MediaDeliveryService
    notification_dispatcher: NotificationDispatcher
    telegram_notifier: TelegramNotifier
    worker_runner: WorkerRunner
