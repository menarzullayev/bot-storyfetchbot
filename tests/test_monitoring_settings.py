"""Monitoring settings: off by default, secrets hidden from repr, port range enforced."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from storyfetch.shared.monitoring.settings import MonitoringSettings


def test_defaults_turn_optional_features_off(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("HC_PING_KEY", "SENTRY_DSN", "HEALTH_PORT", "HC_SLUG"):
        monkeypatch.delenv(name, raising=False)
    settings = MonitoringSettings(_env_file=None)

    assert settings.hc_ping_key is None
    assert settings.sentry_dsn is None
    assert settings.health_port == 8080
    assert settings.hc_slug == "storyfetch-bot"


def test_secrets_are_hidden_in_repr_and_port_is_range_checked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HC_PING_KEY", "PINGKEY-XYZ")
    monkeypatch.setenv("SENTRY_DSN", "https://secret@o0.ingest.sentry.io/1")
    settings = MonitoringSettings(_env_file=None)

    assert "PINGKEY-XYZ" not in repr(settings)
    assert "secret@o0" not in repr(settings)
    assert settings.hc_ping_key is not None
    assert settings.hc_ping_key.get_secret_value() == "PINGKEY-XYZ"

    monkeypatch.setenv("HEALTH_PORT", "70000")
    with pytest.raises(ValidationError):
        MonitoringSettings(_env_file=None)
