"""Tests for STORY-2 settings system."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.exceptions import SettingsValidationError

VALID_ENV = """
APP_ENV=dev
MASTER_BOT_TOKEN=123456789:AAFakeTokenForTestsOnly
MASTER_BOT_USERNAME=StoryFetchBot
MASTER_TELEGRAM_API_ID=12345678
MASTER_TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
MASTER_ENCRYPTION_KEY=01234567890123456789012345678901
DATABASE_URL=sqlite+aiosqlite:///./data/test.db
STORAGE_ROOT=./data/test
ROOT_ADMINS_IDS=111,222
ADMINS_IDS=111,222,333
BOTS_TOKEN=999:extra,888:extra2
DEFAULT_LOCALE=en
MAX_JOB_RETRIES=5
WATCH_MIN_CHECK_INTERVAL_SECONDS=60
WATCH_MAX_CHECK_INTERVAL_SECONDS=600
"""


@pytest.fixture
def valid_env_file(tmp_path: Path) -> Path:
    env_path = tmp_path / ".env"
    env_path.write_text(VALID_ENV.strip(), encoding="utf-8")
    return env_path


def test_load_settings_reads_env_and_validates(valid_env_file: Path) -> None:
    settings = load_settings(env_file=valid_env_file)

    assert settings.app.env == "dev"
    assert settings.bot.token.startswith("123456789:")
    assert settings.bot.username == "StoryFetchBot"
    assert settings.bot.extra_tokens == ["999:extra", "888:extra2"]
    assert settings.admin.root_admin_ids == [111, 222]
    assert settings.admin.admin_ids == [111, 222, 333]
    assert settings.telegram.api_id == 12345678
    assert settings.database.url.endswith("test.db")
    assert settings.storage.root == Path("./data/test")
    assert len(settings.security.encryption_key) >= 32
    assert settings.worker.max_job_retries == 5
    assert settings.watch.min_check_interval_seconds == 60
    assert settings.i18n.default_locale == "en"


def test_missing_bot_token_fails_startup(valid_env_file: Path) -> None:
    content = VALID_ENV.replace(
        "MASTER_BOT_TOKEN=123456789:AAFakeTokenForTestsOnly",
        "MASTER_BOT_TOKEN=",
    )
    bad_env = valid_env_file.parent / "bad.env"
    bad_env.write_text(content.strip(), encoding="utf-8")

    with pytest.raises(SettingsValidationError, match="MASTER_BOT_TOKEN"):
        load_settings(env_file=bad_env)


def test_short_encryption_key_fails(valid_env_file: Path) -> None:
    content = VALID_ENV.replace(
        "MASTER_ENCRYPTION_KEY=01234567890123456789012345678901",
        "MASTER_ENCRYPTION_KEY=short-key",
    )
    bad_env = valid_env_file.parent / "bad-enc.env"
    bad_env.write_text(content.strip(), encoding="utf-8")

    with pytest.raises(SettingsValidationError, match="MASTER_ENCRYPTION_KEY"):
        load_settings(env_file=bad_env)


def test_watch_interval_order_validated(valid_env_file: Path) -> None:
    content = VALID_ENV.replace(
        "WATCH_MIN_CHECK_INTERVAL_SECONDS=60",
        "WATCH_MIN_CHECK_INTERVAL_SECONDS=900",
    ).replace(
        "WATCH_MAX_CHECK_INTERVAL_SECONDS=600",
        "WATCH_MAX_CHECK_INTERVAL_SECONDS=300",
    )
    bad_env = valid_env_file.parent / "bad-watch.env"
    bad_env.write_text(content.strip(), encoding="utf-8")

    with pytest.raises((SettingsValidationError, ValidationError)):
        load_settings(env_file=bad_env)


def test_prod_requires_root_admins(valid_env_file: Path) -> None:
    content = VALID_ENV.replace("APP_ENV=dev", "APP_ENV=prod").replace(
        "ROOT_ADMINS_IDS=111,222",
        "ROOT_ADMINS_IDS=",
    )
    bad_env = valid_env_file.parent / "bad-prod.env"
    bad_env.write_text(content.strip(), encoding="utf-8")

    with pytest.raises(SettingsValidationError, match="ROOT_ADMINS_IDS"):
        load_settings(env_file=bad_env)
