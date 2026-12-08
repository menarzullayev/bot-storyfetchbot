"""Activity scoring for watch targets (STORY-114)."""

from __future__ import annotations

from datetime import UTC, datetime

from storyfetch.modules.target.domain.target import Target
from storyfetch.modules.watch.domain.watch import Watch


def compute_activity_score(
    target: Target,
    *,
    active_watcher_count: int,
    now: datetime | None = None,
) -> float:
    """Higher score = more active target, poll more frequently."""
    current = now or datetime.now(UTC)
    score = float(active_watcher_count) * 10.0
    if target.last_story_date is not None:
        age = (current - target.last_story_date).total_seconds()
        if age < 3600:
            score += 30.0
        elif age < 86400:
            score += 15.0
    if target.last_check_at is not None:
        since_check = (current - target.last_check_at).total_seconds()
        score += min(since_check / 300.0, 20.0)
    return score


def has_pending_notification(target: Target, watch: Watch) -> bool:
    """True when target has stories not yet delivered to this watcher (ADR-038)."""
    if target.last_story_id is None:
        return False
    if watch.last_notified_story_id is None:
        return True
    return target.last_story_id > watch.last_notified_story_id
