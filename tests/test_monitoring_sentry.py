"""Sentry: token and secret scrub, PII drop, and init wiring."""

from __future__ import annotations

import logging
from typing import Any, cast

import pytest
import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

from storyfetch.shared.monitoring import sentry as sentry_module
from storyfetch.shared.monitoring.sentry import init_sentry, scrub_event, scrub_text

TOKEN = "123456789:AAEhBP0av28iyiosn9sEWTzRZEPaxEGWbfz"


def test_scrub_text_redacts_bot_token() -> None:
    assert scrub_text(f"token is {TOKEN} ok") == "token is [redacted-token] ok"


def test_scrub_event_drops_user_and_filters_secret_keys_and_strings() -> None:
    event: dict[str, Any] = {
        "user": {"id": 42},
        "message": f"call failed with {TOKEN}",
        "extra": {"api_hash": "abc", "session_string": "xyz", "chat": "ok"},
        "breadcrumbs": [{"data": {"password": "p"}, "message": TOKEN}],
    }
    scrubbed = scrub_event(cast(Any, event), cast(Any, {}))

    assert "user" not in scrubbed
    assert scrubbed["message"] == "call failed with [redacted-token]"
    assert scrubbed["extra"] == {
        "api_hash": "[filtered]",
        "session_string": "[filtered]",
        "chat": "ok",
    }
    assert scrubbed["breadcrumbs"] == [
        {"data": {"password": "[filtered]"}, "message": "[redacted-token]"}
    ]


def test_init_sentry_does_nothing_without_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[object] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: called.append(kw))

    assert init_sentry(None, environment="dev", release="0.1") is False
    assert init_sentry("", environment="dev", release="0.1") is False
    assert called == []


def test_init_sentry_wires_error_only_logging_scrub_and_no_traces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}
    integrations: list[dict[str, Any]] = []

    def fake_init(**kwargs: Any) -> None:
        captured.update(kwargs)

    def fake_logging(**kwargs: Any) -> LoggingIntegration:
        integrations.append(kwargs)
        return LoggingIntegration(**kwargs)

    monkeypatch.setattr(sentry_sdk, "init", fake_init)
    monkeypatch.setattr(sentry_module, "LoggingIntegration", fake_logging)

    assert init_sentry("https://k@o0.ingest.sentry.io/1", environment="prod", release="0.1") is True

    assert captured["dsn"] == "https://k@o0.ingest.sentry.io/1"
    assert captured["environment"] == "prod"
    assert captured["traces_sample_rate"] == 0.0
    assert captured["before_send"] is scrub_event
    assert integrations == [{"level": logging.INFO, "event_level": logging.ERROR}]
