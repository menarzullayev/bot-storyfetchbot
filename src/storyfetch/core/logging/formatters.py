"""JSON formatters and structlog processors."""

from __future__ import annotations

import logging
from typing import Any

import structlog


def normalize_event_field(
    _logger: structlog.types.WrappedLogger,
    _method: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Ensure `event` is present and the structlog message key mirrors it."""
    event = event_dict.get("event")
    if event is not None:
        event_dict["event"] = str(event)
    return event_dict


def resolve_stdlib_level(log_level: str) -> int:
    """Map application log level to stdlib logging level (RAW → DEBUG)."""
    if log_level == "RAW":
        return logging.DEBUG
    level = getattr(logging, log_level)
    if not isinstance(level, int):
        msg = f"Unknown log level: {log_level}"
        raise ValueError(msg)
    return level
