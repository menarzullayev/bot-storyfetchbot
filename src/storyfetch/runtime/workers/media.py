"""Media worker — media_free and media_premium queues (STORY-71/72)."""

from __future__ import annotations

from storyfetch.modules.jobs.application.service import JobQueueService
from storyfetch.modules.jobs.domain.job import Job, JobQueue
from storyfetch.modules.notification.application.contracts.types import DeliveryMediaItem
from storyfetch.modules.onboarding.application.progressive_onboarding import (
    ProgressiveOnboardingService,
)
from storyfetch.modules.session.application.session_selection import SessionSelectionService
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability
from storyfetch.modules.story.application.media_delivery import MediaDeliveryService
from storyfetch.modules.story.application.story import StoryService
from storyfetch.runtime.workers.base import BaseWorker


class MediaWorker(BaseWorker):
    """Processes media download jobs."""

    def __init__(
        self,
        queue: JobQueue,
        queue_service: JobQueueService,
        story_service: StoryService,
        *,
        session_selection: SessionSelectionService | None = None,
        media_delivery: MediaDeliveryService | None = None,
        progressive_onboarding: ProgressiveOnboardingService | None = None,
        poll_interval_seconds: float = 1.0,
    ) -> None:
        if queue not in (JobQueue.MEDIA_FREE, JobQueue.MEDIA_PREMIUM):
            msg = f"MediaWorker requires media queue, got {queue.value}"
            raise ValueError(msg)
        super().__init__(queue, queue_service, poll_interval_seconds=poll_interval_seconds)
        self._story_service = story_service
        self._session_selection = session_selection
        self._media_delivery = media_delivery
        self._progressive_onboarding = progressive_onboarding

    async def handle(self, job: Job) -> None:
        if job.type == "user_download":
            await self._handle_user_download(job)
            return

        payload = job.payload
        raw_input = payload.get("raw_input")
        session_id = payload.get("session_id")
        story_id = payload.get("story_id")
        if raw_input is None or session_id is None or story_id is None:
            msg = "media job requires raw_input, session_id, story_id"
            raise ValueError(msg)
        resolved = await self._story_service.resolve_input(str(raw_input))
        await self._story_service.download_story(resolved, int(session_id), int(story_id))

    async def _handle_user_download(self, job: Job) -> None:
        if self._session_selection is None or self._media_delivery is None:
            msg = "user_download requires session_selection and media_delivery"
            raise RuntimeError(msg)

        payload = job.payload
        raw_input = payload.get("raw_input")
        chat_id = payload.get("chat_id")
        story_id = payload.get("story_id")
        if raw_input is None or chat_id is None:
            msg = "user_download job requires raw_input and chat_id"
            raise ValueError(msg)

        resolved = await self._story_service.resolve_input(str(raw_input))
        scored = await self._session_selection.select_for_capability(SessionCapability.DOWNLOAD)
        if scored is None or scored.session.id is None:
            msg = "No active session available for story download"
            raise RuntimeError(msg)

        session_id = scored.session.id
        if story_id is None:
            metadata = await self._story_service.fetch_stories(resolved, session_id)
            if metadata.latest_story_id is None:
                msg = "No stories available for target"
                raise LookupError(msg)
            story_id = metadata.latest_story_id

        download = await self._story_service.download_story(
            resolved,
            session_id,
            int(story_id),
        )
        caption = resolved.username or resolved.title
        await self._media_delivery.deliver(
            int(chat_id),
            DeliveryMediaItem(
                local_path=download.local_path,
                media_type=download.media_type,
                caption=caption,
            ),
        )
        if self._progressive_onboarding is not None:
            await self._progressive_onboarding.maybe_notify_after_download(
                telegram_user_id=int(chat_id),
                target_username=resolved.username,
            )
