"""Tests for STORY-3 structured logging."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

import pytest

from storyfetch.shared.config.models import (
    AdminSettings,
    AppSettings,
    BotSettings,
    DatabaseSettings,
    DiagnosticsSettings,
    I18nSettings,
    SecuritySettings,
    Settings,
    StorageSettings,
    TelegramSettings,
    WatchSettings,
    WorkerSettings,
)
from storyfetch.shared.logging import (
    EventNames,
    configure_app_logging,
    get_logger,
    reset_logging_config,
)
from storyfetch.shared.logging.app_logging import resolve_stdlib_level
from storyfetch.shared.logging.logger import StructuredLogger


@pytest.fixture(autouse=True)
def _reset_logging() -> Iterator[None]:
    reset_logging_config()
    yield
    reset_logging_config()


@pytest.fixture
def app_settings() -> AppSettings:
    return AppSettings.model_construct(
        name="Story Fetch Test",
        env="staging",
        version="0.0.1-test",
        log_level="INFO",
    )


@pytest.fixture
def minimal_settings(app_settings: AppSettings) -> Settings:
    return Settings(
        app=app_settings,
        bot=BotSettings.model_construct(token="t", username="u", bots_token=""),
        admin=AdminSettings.model_construct(root_admins_ids="1", admins_ids="1"),
        telegram=TelegramSettings.model_construct(api_id=1, api_hash="h"),
        database=DatabaseSettings.model_construct(url="sqlite:///./test.db"),
        storage=StorageSettings.model_construct(root=__import__("pathlib").Path("./data")),
        security=SecuritySettings.model_construct(encryption_key="0" * 32),
        worker=WorkerSettings.model_construct(max_job_retries=3),
        watch=WatchSettings.model_construct(
            min_check_interval_seconds=60,
            max_check_interval_seconds=600,
        ),
        i18n=I18nSettings.model_construct(default_locale="en"),
        diagnostics=DiagnosticsSettings.model_construct(e2e_capture_path=None),
    )


def test_resolve_stdlib_level_raw_maps_to_debug() -> None:
    assert resolve_stdlib_level("RAW") == logging.DEBUG
    assert resolve_stdlib_level("INFO") == logging.INFO


def test_json_structured_log(capsys: pytest.CaptureFixture[str], app_settings: AppSettings) -> None:
    configure_app_logging(app_settings)
    logger = get_logger("watch.scheduler")
    logger.info(
        event=EventNames.WATCH_CHECK_FINISHED,
        target_id=123,
        duration_ms=120,
    )

    output = capsys.readouterr().out.strip()
    entry = json.loads(output.splitlines()[-1])

    assert "timestamp" in entry
    assert entry["level"] == "info"
    assert entry["module"] == "watch.scheduler"
    assert entry["event"] == "watch_check_finished"
    assert entry["target_id"] == 123
    assert entry["duration_ms"] == 120


def test_log_level_from_settings(capsys: pytest.CaptureFixture[str]) -> None:
    configure_app_logging(
        AppSettings.model_construct(
            name="Test",
            env="staging",
            version="0.0.1",
            log_level="ERROR",
        )
    )
    logger = get_logger("storyfetch.test")

    logger.info(event=EventNames.APP_STARTED)
    logger.error(event=EventNames.JOB_FAILED, job_id="abc")

    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["event"] == "job_failed"


def test_event_catalog_values_are_snake_case() -> None:
    for event in EventNames:
        assert event.value == event.value.lower()
        assert " " not in event.value


def test_structured_logger_requires_event_keyword() -> None:
    logger = StructuredLogger("test.module")
    with pytest.raises(TypeError):
        logger.info()  # type: ignore[call-arg]


def test_log_startup_configures_structured_logging(
    capsys: pytest.CaptureFixture[str],
    minimal_settings: Settings,
) -> None:
    """APP_STARTED uses the same structured logging contract as other catalogued events."""
    configure_app_logging(minimal_settings.app)
    logger = get_logger("storyfetch.test_startup")
    logger.info(
        event=EventNames.APP_STARTED,
        app_name=minimal_settings.app.name,
        app_env=minimal_settings.app.env,
        app_version=minimal_settings.app.version,
        log_level=minimal_settings.app.log_level,
    )

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert lines[0]["event"] == EventNames.APP_STARTED.value
