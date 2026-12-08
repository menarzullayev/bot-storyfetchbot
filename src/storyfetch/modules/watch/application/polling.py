"""Polling service — watch check engine (STORY-113)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import JobQueue
from storyfetch.modules.notification.application.notification_scheduling import (
    NotificationSchedulingService,
)
from storyfetch.modules.session.application.session_selection import SessionSelectionService
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability
from storyfetch.modules.story.application.provider_manager import ProviderManager
from storyfetch.modules.story.application.story_detection import StoryDetectionService
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.modules.watch.application.activity import compute_activity_score
from storyfetch.modules.watch.application.scheduling import compute_next_check
from storyfetch.modules.watch.application.watch import WatchService
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


class PollingService:
    """Polls targets for new stories and schedules notifications."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        provider_manager: ProviderManager,
        watch_service: WatchService,
        detection_service: StoryDetectionService,
        notification_service: NotificationSchedulingService,
        queue_service: JobQueueService,
        session_selection: SessionSelectionService,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._provider_manager = provider_manager
        self._watch_service = watch_service
        self._detection_service = detection_service
        self._notification_service = notification_service
        self._queue_service = queue_service
        self._session_selection = session_selection
        self._logger = logger or get_logger("storyfetch.modules.watch.application.polling")

    async def enqueue_due_checks(self, *, limit: int = 50) -> list[int]:
        now = datetime.now(UTC)
        job_ids: list[int] = []
        async with self._uow_factory() as uow:
            due_targets = await uow.targets.list_due_for_check(before=now, limit=limit)
        for target in due_targets:
            if target.id is None:
                continue
            scored = await self._session_selection.select_for_capability(SessionCapability.WATCH)
            if scored is None or scored.session.id is None:
                self._logger.error(
                    event=EventNames.WATCH_CHECK_FINISHED,
                    target_id=target.id,
                    reason="no_session_available",
                )
                continue
            job = await self._queue_service.enqueue(
                JobQueue.WATCH_CHECK,
                "check_target",
                {"target_id": target.id, "session_id": scored.session.id},
            )
            if job.id is not None:
                job_ids.append(job.id)
        return job_ids

    async def check_target(self, target_id: int, session_id: int) -> None:
        self._logger.info(event=EventNames.WATCH_CHECK_STARTED, target_id=target_id)
        try:
            async with self._uow_factory() as uow:
                target = await uow.targets.get_by_id(target_id)
                if target is None:
                    msg = f"Target {target_id} not found"
                    raise LookupError(msg)
                resolved = ResolvedTarget(
                    telegram_user_id=target.telegram_user_id,
                    username=target.username,
                    title=target.title,
                    entity_type=target.entity_type,
                )
            provider = await self._provider_manager.get_story_provider()
            if provider is None:
                msg = "No story provider available"
                raise LookupError(msg)
            metadata = await provider.fetch(resolved, session_id)
            watches = await self._watch_service.list_active_watches_for_target(target_id)
            watcher_count = len(watches)
            activity = compute_activity_score(target, active_watcher_count=watcher_count)
            schedule = compute_next_check(self._settings, target, activity_score=activity)
            previous_story_id = target.last_story_id
            self._detection_service.apply_polling_update(target, metadata)
            result = self._detection_service.detect(
                target,
                metadata,
                watches,
                previous_story_id=previous_story_id,
            )
            async with self._uow_factory() as uow:
                await uow.targets.save(result.target)
                await uow.commit()
            if result.is_new and result.latest_story_id is not None:
                watch_ids = [w.id for w in result.watches_to_notify if w.id is not None]
                await self._notification_service.schedule_notifications(
                    watch_ids,
                    result.latest_story_id,
                )
            self._logger.info(
                event=EventNames.WATCH_CHECK_FINISHED,
                target_id=target_id,
                latest_story_id=result.latest_story_id,
                next_interval=schedule.interval_seconds,
            )
        except Exception:
            self._logger.error(event=EventNames.WATCH_CHECK_FINISHED, target_id=target_id)
            raise
