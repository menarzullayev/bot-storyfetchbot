"""Dependency injection container — STORY-8."""

from __future__ import annotations

from typing import ClassVar

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from storyfetch.config.models import Settings
from storyfetch.core.logging import StructuredLogger, get_logger
from storyfetch.core.services import Services
from storyfetch.db.lifecycle import get_engine, get_session_factory
from storyfetch.db.uow import UnitOfWork
from storyfetch.domain.job import JobQueue
from storyfetch.i18n.loader import I18n, get_i18n
from storyfetch.providers.registry import ProviderRegistry
from storyfetch.providers.story.v1 import register_story_provider_v1
from storyfetch.queue.service import JobQueueService
from storyfetch.services.account import AccountService
from storyfetch.services.channel_gate import ChannelGateService
from storyfetch.services.delivery_retry import DeliveryRetryService
from storyfetch.services.delivery_tracking import DeliveryTracking
from storyfetch.services.download import DownloadService
from storyfetch.services.login import LoginService
from storyfetch.services.login_state import LoginStateStore
from storyfetch.services.logout import LogoutService
from storyfetch.services.media_delivery import MediaDeliveryService
from storyfetch.services.notification_dispatcher import NotificationDispatcher
from storyfetch.services.notification_scheduling import NotificationSchedulingService
from storyfetch.services.polling import PollingService
from storyfetch.services.progressive_onboarding import ProgressiveOnboardingService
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
from storyfetch.services.username_lookup import UsernameLookupService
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
from storyfetch.workers.media import MediaWorker
from storyfetch.workers.notification import NotificationWorker
from storyfetch.workers.runner import build_worker_runner
from storyfetch.workers.storage_cleanup import StorageCleanupWorker
from storyfetch.workers.watch import WatchWorker


class Container:
    """Application DI container — lazy singleton with typed providers."""

    _instance: ClassVar[Container | None] = None

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._logger: StructuredLogger | None = None
        self._ready = False
        self._i18n: I18n | None = None
        self._services: Services | None = None
        self._userbot_manager: UserbotManager | None = None
        self._login_state: LoginStateStore | None = None
        self._runtime_provider_registry: ProviderRegistry | None = None

    @classmethod
    def create(cls, settings: Settings) -> Container:
        if cls._instance is None:
            cls._instance = cls(settings)
        return cls._instance

    @classmethod
    def get(cls) -> Container:
        if cls._instance is None:
            msg = "Container not initialized — call bootstrap() first"
            raise RuntimeError(msg)
        return cls._instance

    @classmethod
    def try_get(cls) -> Container | None:
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Clear singleton — tests only."""
        cls._instance = None

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def logger(self) -> StructuredLogger:
        if self._logger is None:
            self._logger = get_logger("storyfetch.app")
        return self._logger

    @property
    def i18n(self) -> I18n:
        if self._i18n is None:
            self._i18n = get_i18n(self._settings.i18n.default_locale)
        return self._i18n

    @property
    def engine(self) -> AsyncEngine:
        self._ensure_ready()
        return get_engine()

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        self._ensure_ready()
        return get_session_factory()

    @property
    def is_ready(self) -> bool:
        return self._ready

    @property
    def services(self) -> Services:
        self._ensure_ready()
        if self._services is None:
            self._services = self._build_services()
        return self._services

    def mark_ready(self) -> None:
        self._ready = True

    def mark_stopped(self) -> None:
        self._ready = False

    def unit_of_work(self) -> UnitOfWork:
        self._ensure_ready()
        return UnitOfWork(get_session_factory())

    def _uow_factory(self) -> UnitOfWork:
        return self.unit_of_work()

    def _build_services(self) -> Services:
        uow_factory = self._uow_factory
        settings = self._settings
        session_storage = SessionStorageManager(settings, uow_factory)
        userbot_factory = KurigramClientFactory(settings)
        if self._userbot_manager is None:
            self._userbot_manager = UserbotManager(userbot_factory)
        if self._login_state is None:
            self._login_state = LoginStateStore()
        if self._runtime_provider_registry is None:
            self._runtime_provider_registry = ProviderRegistry()

        temp_storage = TempStorageManager(settings)
        cleanup_service = CleanupService(settings, uow_factory, temp_storage)
        retention_service = RetentionService(settings, temp_storage)
        runtime_registry = self._runtime_provider_registry
        story_provider = register_story_provider_v1(self._userbot_manager, temp_storage)
        runtime_registry.register(story_provider)

        provider_registry_service = ProviderRegistryService(uow_factory, runtime_registry)
        provider_manager = ProviderManager(uow_factory, provider_registry_service)
        session_registry = SessionRegistryService(uow_factory)
        sessions_screen = SessionsScreenService(uow_factory, session_storage)
        cooldown_manager = CooldownManager(uow_factory)
        session_selection = SessionSelectionService(uow_factory, session_registry)
        username_lookup = UsernameLookupService(session_selection, self._userbot_manager)
        universal_resolver = UniversalResolverService(
            lookup_username=username_lookup.lookup,
        )
        download_service = DownloadService(uow_factory, provider_manager)
        story_service = StoryService(
            uow_factory,
            universal_resolver,
            provider_manager,
            download_service,
        )
        queue_service = JobQueueService(settings, uow_factory)
        lifecycle_manager = LifecycleManager(
            settings,
            cleanup_service,
            retention_service,
            queue_service,
            uow_factory,
        )
        session_scheduler = SessionSchedulerService(
            settings,
            uow_factory,
            session_registry,
            cooldown_manager,
        )
        watch_service = WatchService(uow_factory)
        channel_gate_service = ChannelGateService(uow_factory)
        story_detection = StoryDetectionService()
        delivery_tracking = DeliveryTracking(uow_factory)
        delivery_retry = DeliveryRetryService(settings, uow_factory, queue_service)
        from storyfetch.bot.factory import create_bot
        from storyfetch.bot.notifier.telegram_notifier import TelegramNotifier

        telegram_notifier = TelegramNotifier(create_bot(settings))
        media_delivery = MediaDeliveryService(telegram_notifier)
        progressive_onboarding = ProgressiveOnboardingService(
            uow_factory,
            telegram_notifier,
            get_i18n(settings.i18n.default_locale),
        )
        notification_dispatcher = NotificationDispatcher(
            uow_factory,
            story_service,
            media_delivery,
            delivery_tracking,
            session_selection,
        )
        notification_scheduling = NotificationSchedulingService(
            uow_factory,
            queue_service,
            delivery_tracking,
        )
        polling_service = PollingService(
            settings,
            uow_factory,
            provider_manager,
            watch_service,
            story_detection,
            notification_scheduling,
            queue_service,
            session_selection,
        )

        media_free_worker = MediaWorker(
            JobQueue.MEDIA_FREE,
            queue_service,
            story_service,
            session_selection=session_selection,
            media_delivery=media_delivery,
            progressive_onboarding=progressive_onboarding,
        )
        media_premium_worker = MediaWorker(
            JobQueue.MEDIA_PREMIUM,
            queue_service,
            story_service,
            session_selection=session_selection,
            media_delivery=media_delivery,
            progressive_onboarding=progressive_onboarding,
        )
        watch_check_worker = WatchWorker(
            queue_service,
            polling_service,
        )
        watch_notify_worker = NotificationWorker(
            queue_service,
            notification_dispatcher,
            delivery_tracking,
            delivery_retry,
        )
        admin_worker = AdminWorker(queue_service)
        storage_cleanup_worker = StorageCleanupWorker(queue_service, lifecycle_manager)
        worker_runner = build_worker_runner(
            media_free=media_free_worker,
            media_premium=media_premium_worker,
            watch_check=watch_check_worker,
            watch_notify=watch_notify_worker,
            admin=admin_worker,
            storage_cleanup=storage_cleanup_worker,
        )

        return Services(
            channel_gate=channel_gate_service,
            account=AccountService(uow_factory, channel_gate_service),
            user_bootstrap=UserBootstrapService(settings, uow_factory),
            login=LoginService(
                uow_factory,
                session_storage,
                self._userbot_manager,
                self._login_state,
            ),
            logout=LogoutService(
                uow_factory,
                session_storage,
                self._userbot_manager,
            ),
            session_restore=SessionRestoreService(
                uow_factory,
                session_storage,
                self._userbot_manager,
            ),
            session_validation=SessionValidationService(
                uow_factory,
                session_storage,
                self._userbot_manager,
            ),
            session_storage=session_storage,
            userbot_manager=self._userbot_manager,
            userbot_factory=userbot_factory,
            login_state=self._login_state,
            universal_resolver=universal_resolver,
            provider_registry=provider_registry_service,
            provider_manager=provider_manager,
            runtime_provider_registry=runtime_registry,
            temp_storage=temp_storage,
            cleanup=cleanup_service,
            retention=retention_service,
            lifecycle=lifecycle_manager,
            download=download_service,
            story=story_service,
            queue=queue_service,
            session_registry=session_registry,
            sessions_screen=sessions_screen,
            session_selection=session_selection,
            session_scheduler=session_scheduler,
            cooldown_manager=cooldown_manager,
            watch=watch_service,
            polling=polling_service,
            story_detection=story_detection,
            notification_scheduling=notification_scheduling,
            delivery_tracking=delivery_tracking,
            delivery_retry=delivery_retry,
            media_delivery=media_delivery,
            notification_dispatcher=notification_dispatcher,
            telegram_notifier=telegram_notifier,
            worker_runner=worker_runner,
        )

    async def shutdown_services(self) -> None:
        if self._services is not None:
            await self._services.worker_runner.stop_all()
        if self._userbot_manager is not None:
            await self._userbot_manager.disconnect_all()

    def _ensure_ready(self) -> None:
        if not self._ready:
            msg = "Container not ready — call bootstrap() first"
            raise RuntimeError(msg)
