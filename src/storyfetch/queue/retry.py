"""Retry engine — exponential backoff for failed jobs (STORY-77)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def compute_retry_delay(attempt: int, *, base_seconds: int = 30) -> timedelta:
    """Exponential backoff: base * 2^(attempt-1), capped at 1 hour."""
    if attempt < 1:
        attempt = 1
    delay = base_seconds * (2 ** (attempt - 1))
    return timedelta(seconds=min(delay, 3600))


def next_retry_at(attempt: int, *, base_seconds: int = 30) -> datetime:
    return datetime.now(UTC) + compute_retry_delay(attempt, base_seconds=base_seconds)
