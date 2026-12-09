"""Shared pytest fixtures for repository and bootstrap tests."""

from __future__ import annotations

import shutil
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from hypothesis import HealthCheck
from hypothesis import settings as hypothesis_settings

from storyfetch.runtime.container import Container
from storyfetch.shared.db.lifecycle import shutdown_database
from storyfetch.shared.logging import reset_logging_config

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VALID_ENV = """
APP_ENV=dev
MASTER_BOT_TOKEN=123456789:AAFakeTokenForTestsOnly
MASTER_BOT_USERNAME=StoryFetchBot
MASTER_TELEGRAM_API_ID=12345678
MASTER_TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
MASTER_ENCRYPTION_KEY=01234567890123456789012345678901
STORAGE_ROOT=./data/test
ROOT_ADMINS_IDS=111
ADMINS_IDS=111
"""


@pytest.fixture(autouse=True)
def _no_inherited_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    # An exported DATABASE_URL (the CI matrix sets one per engine) overrides every .env file
    # the tests write, so each test would hit the wrong database. Each test sets its own.
    monkeypatch.delenv("DATABASE_URL", raising=False)


@pytest.fixture(autouse=True)
def _reset_logging_state() -> Iterator[None]:
    reset_logging_config()
    yield
    reset_logging_config()


@pytest.fixture
def settings_env(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Valid test settings, so load_settings() never depends on a developer's local .env."""
    env_path = tmp_path_factory.mktemp("settings") / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\n", encoding="utf-8")
    monkeypatch.setenv("STORYFETCH_ENV_FILE", str(env_path))


@pytest.fixture(scope="session")
def _migrated_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Alembic head applied once per run; each test copies this file (0008.111)."""
    db_dir = tmp_path_factory.mktemp("template")
    template = db_dir / "template.db"
    database_url = f"sqlite+aiosqlite:///{template}"
    env_path = db_dir / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\nDATABASE_URL={database_url}\n", encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("DATABASE_URL", raising=False)  # session setup runs before the per-test reset
        mp.chdir(PROJECT_ROOT)
        mp.setenv("STORYFETCH_ENV_FILE", str(env_path))
        cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
        cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
        command.upgrade(cfg, "head")
    return template


@pytest.fixture
def alembic_db(
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    _migrated_template: Path,
) -> str:
    # Not tmp_path: storage tests clean tmp_path; the DB must not look like an orphan file.
    db_dir = tmp_path_factory.mktemp("db")
    db_path = db_dir / "repo_test.db"
    shutil.copyfile(_migrated_template, db_path)  # same state as a fresh `alembic upgrade head`
    database_url = f"sqlite+aiosqlite:///{db_path}"

    env_path = db_dir / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\nDATABASE_URL={database_url}\n", encoding="utf-8")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("STORYFETCH_ENV_FILE", str(env_path))
    return database_url


@pytest.fixture(autouse=True)
async def reset_container_and_db() -> AsyncIterator[None]:
    Container.reset()
    await shutdown_database()
    yield
    Container.reset()
    await shutdown_database()


hypothesis_settings.register_profile(
    "ci",
    max_examples=50,
    deadline=None,
    derandomize=True,
    suppress_health_check=[HealthCheck.too_slow],
)
hypothesis_settings.load_profile("ci")
