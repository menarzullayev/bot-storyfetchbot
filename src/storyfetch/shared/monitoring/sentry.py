"""Sentry setup: errors only from logging, PII off, token scrub before send (0008.11e)."""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any, cast

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

if TYPE_CHECKING:
    from sentry_sdk.types import Event, Hint

# Telegram bot token: "<bot id>:<secret>".
_TOKEN = re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b")
_SENSITIVE = ("token", "password", "secret", "api_hash", "session_string", "authorization", "dsn")


def scrub_text(text: str) -> str:
    return _TOKEN.sub("[redacted-token]", text)


def _is_sensitive(key: object) -> bool:
    return isinstance(key, str) and any(part in key.lower() for part in _SENSITIVE)


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: "[filtered]" if _is_sensitive(k) else _scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    if isinstance(value, str):
        return scrub_text(value)
    return value


def scrub_event(event: Event, hint: Hint) -> Event:
    """Drop the user identity and scrub tokens and secret-named fields from every string."""
    event.pop("user", None)
    return cast("Event", _scrub(event))


def init_sentry(dsn: str | None, *, environment: str, release: str) -> bool:
    """Start Sentry when a DSN is set. Returns False (and does nothing) when it is empty."""
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=release,
        # sentry-sdk 3 has no send_default_pii option (PII is off); scrub_event drops `user`.
        traces_sample_rate=0.0,
        integrations=[LoggingIntegration(level=logging.INFO, event_level=logging.ERROR)],
        before_send=scrub_event,
    )
    return True
