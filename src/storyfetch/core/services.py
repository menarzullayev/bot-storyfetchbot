"""Application service registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from storyfetch.providers.registry import ProviderRegistry
from storyfetch.queue.service import JobQueueService
from storyfetch.services.account import AccountService
from storyfetch.services.channel_gate import ChannelGateService
from storyfetch.services.download import DownloadService
from storyfetch.services.login import LoginService
from storyfetch.services.login_state import LoginStateStore
from storyfetch.services.logout import LogoutService
from storyfetch.services.delivery_retry import DeliveryRetryService
from storyfetch.services.delivery_tracking import DeliveryTracking
from storyfetch.services.media_delivery import MediaDeliveryService
from storyfetch.services.notification_dispatcher import NotificationDispatcher
from storyfetch.services.notification_scheduling import NotificationSchedulingService
from storyfetch.services.polling import PollingService
from storyfetch.services.provider_manager import ProviderManager
from storyfetch.services.provider_registry import ProviderRegistryService
from storyfetch.services.session_registry import SessionRegistryService
from storyfetch.services.session_restore import SessionRestoreService
from storyfetch.services.session_scheduler import SessionSchedulerService
from storyfetch.services.session_selection import SessionSelectionService
from storyfetch.services.session_validation import SessionValidationService
from storyfetch.services.sessions_screen import SessionsScreenService
from storyfetch.services.story import StoryService
from storyfetch.services.story_detection import StoryDetectionService
from storyfetch.services.universal_resolver import UniversalResolverService
from storyfetch.services.user_bootstrap import UserBootstrapService
from storyfetch.services.watch import WatchService
from storyfetch.sessions.cooldown import CooldownManager
from storyfetch.sessions.manager import SessionStorageManager
from storyfetch.storage.cleanup import CleanupService
from storyfetch.storage.lifecycle import LifecycleManager
from storyfetch.storage.retention import RetentionService
from storyfetch.storage.temp import TempStorageManager
from storyfetch.userbot.factory import KurigramClientFactory
from storyfetch.userbot.manager import UserbotManager
from storyfetch.workers.admin import AdminWorker
from storyfetch.workers.storage_cleanup import StorageCleanupWorker
from storyfetch.workers.media import MediaWorker
from storyfetch.workers.runner import WorkerRunner

if TYPE_CHECKING:
    from storyfetch.bot.notifier.telegram_notifier import TelegramNotifier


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
