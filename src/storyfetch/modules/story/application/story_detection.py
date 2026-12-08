"""Story detection service (STORY-116)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from storyfetch.modules.story.application.contracts.types import StoryMetadata
from storyfetch.modules.target.domain.target import Target
from storyfetch.modules.watch.application.activity import has_pending_notification
from storyfetch.modules.watch.domain.watch import Watch
from storyfetch.shared.logging import StructuredLogger, get_logger
from storyfetch.shared.logging.events import EventNames


@dataclass(frozen=True, slots=True)
class StoryDetectionResult:
    target: Target
    previous_story_id: int | None
    latest_story_id: int | None
    is_new: bool
    watches_to_notify: tuple[Watch, ...]


class StoryDetectionService:
    """Detects new stories and identifies watchers needing notification."""

    def __init__(self, logger: StructuredLogger | None = None) -> None:
        self._logger = logger or get_logger("storyfetch.modules.watch.application.detection")

    def detect(
        self,
        target: Target,
        metadata: StoryMetadata,
        watches: list[Watch],
        *,
        previous_story_id: int | None = None,
    ) -> StoryDetectionResult:
        previous = previous_story_id if previous_story_id is not None else target.last_story_id
        latest = metadata.latest_story_id
        is_new = latest is not None and (previous is None or latest > previous)
        to_notify = tuple(w for w in watches if has_pending_notification(target, w))
        if is_new:
            self._logger.info(
                event=EventNames.NEW_STORY_DETECTED,
                target_id=target.id,
                previous_story_id=previous,
                latest_story_id=latest,
            )
        return StoryDetectionResult(
            target=target,
            previous_story_id=previous,
            latest_story_id=latest,
            is_new=is_new,
            watches_to_notify=to_notify,
        )

    def apply_polling_update(
        self,
        target: Target,
        metadata: StoryMetadata,
        *,
        checked_at: datetime | None = None,
    ) -> None:
        now = checked_at or datetime.now(UTC)
        latest_date = None
        if metadata.stories:
            dates = [s.date for s in metadata.stories if s.date is not None]
            latest_date = max(dates) if dates else None
        target.update_polling_state(
            last_story_id=metadata.latest_story_id,
            last_story_date=latest_date,
            last_check_at=now,
        )
