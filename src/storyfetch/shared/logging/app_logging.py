"""Application wiring of the logging template: APP_LOG_LEVEL, dev file log, and the test reset.

The template's `configure_logging()` (setup.py) is the only logging setup; this module adds the
settings-driven level and, in dev, a rotating file that uses the same JSON formatter.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING

import structlog

from storyfetch.shared.logging.setup import configure_logging

if TYPE_CHECKING:
    from storyfetch.shared.config.models import AppSettings

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "app.log"


def resolve_stdlib_level(log_level: str) -> int:
    """Map application log level to stdlib logging level (RAW → DEBUG)."""
    if log_level == "RAW":
        return logging.DEBUG
    level = getattr(logging, log_level)
    if not isinstance(level, int):
        msg = f"Unknown log level: {log_level}"
        raise ValueError(msg)
    return level


def configure_app_logging(app: AppSettings) -> None:
    """Configure the template logging from application settings (idempotent)."""
    configure_logging(
        level=logging.getLevelName(resolve_stdlib_level(app.log_level)),
        log_format=app.log_format,
    )
    if app.env == "dev":
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        root = logging.getLogger()
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        file_handler.setFormatter(root.handlers[0].formatter)
        root.addHandler(file_handler)


def reset_logging_config() -> None:
    """Reset logging state — for tests only."""
    root = logging.getLogger()
    for handler in root.handlers[:]:
        root.removeHandler(handler)
        handler.close()
    structlog.reset_defaults()
