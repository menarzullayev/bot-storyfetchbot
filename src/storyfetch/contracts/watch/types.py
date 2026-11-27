"""Watch contract types (STORY-110)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class PollingSchedule:
    target_id: int
    next_check_at: datetime
    interval_seconds: int
    activity_score: float
