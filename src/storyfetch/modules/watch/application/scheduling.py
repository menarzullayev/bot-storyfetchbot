"""Dynamic polling schedule (STORY-115)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from storyfetch.modules.target.domain.target import Target
from storyfetch.modules.watch.application.contracts.types import PollingSchedule
from storyfetch.shared.config.models import Settings
from storyfetch.shared.domain.ids import require_id


def compute_check_interval(
    settings: Settings,
    *,
    activity_score: float,
) -> int:
    """Map activity score to check interval between min and max."""
    min_iv = settings.watch.min_check_interval_seconds
    max_iv = settings.watch.max_check_interval_seconds
    if activity_score >= 50.0:
        return min_iv
    if activity_score <= 0.0:
        return max_iv
    ratio = min(activity_score / 50.0, 1.0)
    return int(max_iv - ratio * (max_iv - min_iv))


def compute_next_check(
    settings: Settings,
    target: Target,
    *,
    activity_score: float,
    now: datetime | None = None,
) -> PollingSchedule:
    current = now or datetime.now(UTC)
    interval = compute_check_interval(settings, activity_score=activity_score)
    return PollingSchedule(
        target_id=require_id(target.id, "target"),
        next_check_at=current + timedelta(seconds=interval),
        interval_seconds=interval,
        activity_score=activity_score,
    )


def is_due_for_check(target: Target, *, before: datetime) -> bool:
    if target.last_check_at is None:
        return True
    return target.last_check_at <= before
