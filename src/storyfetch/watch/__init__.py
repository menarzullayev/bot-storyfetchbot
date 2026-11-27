"""Watch notifications (EPIC-12)."""

from storyfetch.watch.activity import compute_activity_score, has_pending_notification
from storyfetch.watch.scheduling import compute_check_interval, compute_next_check, is_due_for_check

__all__ = [
    "compute_activity_score",
    "compute_check_interval",
    "compute_next_check",
    "has_pending_notification",
    "is_due_for_check",
]
