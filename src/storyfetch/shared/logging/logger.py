"""Structured logger API — event-first, no free-form messages."""

from __future__ import annotations

from typing import Any

import structlog

from storyfetch.shared.logging.events import EventNames


class StructuredLogger:
    """Logger that requires a catalogued event name and structured context."""

    __slots__ = ("_logger", "_module")

    def __init__(self, module: str) -> None:
        self._module = module
        self._logger = structlog.get_logger(module).bind(module=module)

    def debug(self, *, event: EventNames, **context: Any) -> None:
        self._emit("debug", event, context)

    def info(self, *, event: EventNames, **context: Any) -> None:
        self._emit("info", event, context)

    def warning(self, *, event: EventNames, **context: Any) -> None:
        self._emit("warning", event, context)

    def error(self, *, event: EventNames, **context: Any) -> None:
        self._emit("error", event, context)

    def critical(self, *, event: EventNames, **context: Any) -> None:
        self._emit("critical", event, context)

    def _emit(self, level: str, event: EventNames, context: Any) -> None:
        payload = {"event": event.value, **context}
        getattr(self._logger, level)(**payload)


def get_logger(module: str) -> StructuredLogger:
    """Return a module-scoped structured logger."""
    return StructuredLogger(module)
