"""Tests for STORY-6 Alembic infrastructure."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from storyfetch.shared.db.engine import build_engine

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


@pytest.fixture
def alembic_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Config, str]:
    db_path = tmp_path / "alembic_test.db"
    database_url = f"sqlite+aiosqlite:///{db_path}"

    env_path = tmp_path / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\nDATABASE_URL={database_url}\n", encoding="utf-8")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("STORYFETCH_ENV_FILE", str(env_path))

    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    return cfg, database_url


def test_alembic_versions_directory_has_initial_migration(
    alembic_setup: tuple[Config, str],
) -> None:
    alembic_config, _ = alembic_setup
    script = ScriptDirectory.from_config(alembic_config)
    revisions = script.get_revisions("head")
    assert len(revisions) >= 1
    head = revisions[0]
    assert head.revision == "0016"
    assert head.doc == "add_emoji_catalog_tables"


def test_alembic_upgrade_and_downgrade(alembic_setup: tuple[Config, str]) -> None:
    alembic_config, _ = alembic_setup
    command.upgrade(alembic_config, "head")
    command.downgrade(alembic_config, "base")


def test_upgrade_head_creates_alembic_version_table(alembic_setup: tuple[Config, str]) -> None:
    alembic_config, database_url = alembic_setup

    command.upgrade(alembic_config, "head")

    async def _check() -> None:
        engine: AsyncEngine = build_engine(database_url)
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT version_num FROM alembic_version"))
            row = result.fetchone()
            assert row is not None
            assert row[0] == "0016"
        await engine.dispose()

    import asyncio

    asyncio.run(_check())

    command.downgrade(alembic_config, "base")
