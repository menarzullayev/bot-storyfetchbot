"""Structlog bootstrap — wires settings to handlers and processors."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING, cast

import structlog
from structlog.types import Processor

from storyfetch.shared.logging.formatters import normalize_event_field, resolve_stdlib_level

if TYPE_CHECKING:
    from storyfetch.shared.config.models import AppSettings

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "app.log"

_configured = False


def configure_logging(app: AppSettings | None = None) -> None:
    """Bootstrap structured JSON logging (idempotent)."""
    global _configured

    if app is None:
        from storyfetch.shared.config.loader import load_settings

        app = load_settings().app

    level = resolve_stdlib_level(app.log_level)

    handlers: list[logging.Handler] = [
        logging.StreamHandler(sys.stdout),
    ]

    if app.env == "dev":
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        handlers.append(file_handler)

    logging.basicConfig(
        format="%(message)s",
        level=level,
        handlers=handlers,
        force=True,
    )

    structlog.configure(
        processors=cast(
            list[Processor],
            [
                structlog.contextvars.merge_contextvars,
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso", key="timestamp"),
                normalize_event_field,
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer(),
            ],
        ),
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )

    _configured = True


def reset_logging_config() -> None:
    """Reset bootstrap state — for tests only."""
    global _configured
    _configured = False
    root = logging.getLogger()
    for handler in root.handlers[:]:
        root.removeHandler(handler)
        handler.close()
    structlog.reset_defaults()
