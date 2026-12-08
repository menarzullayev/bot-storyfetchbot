"""Tests for STORY-19 Provider Registry aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.story.domain.provider_registry import ProviderRegistry
from storyfetch.modules.story.infrastructure.models.provider_registry import ProviderRegistryModel
from storyfetch.shared.db.lifecycle import get_session_factory, shutdown_database, startup_database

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
    db_path = tmp_path / "provider_registry_test.db"
    database_url = f"sqlite+aiosqlite:///{db_path}"

    env_path = tmp_path / ".env"
    env_path.write_text(f"{VALID_ENV.strip()}\nDATABASE_URL={database_url}\n", encoding="utf-8")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("STORYFETCH_ENV_FILE", str(env_path))

    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    command.upgrade(cfg, "head")
    return cfg, database_url


@pytest.fixture
async def db_session(alembic_setup: tuple[Config, str]) -> AsyncIterator[AsyncSession]:
    _, database_url = alembic_setup
    await startup_database(database_url)
    factory = get_session_factory()
    async with factory() as session:
        yield session
    await shutdown_database()


def _domain_provider(**overrides: object) -> ProviderRegistry:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "provider_name": "story_provider",
        "provider_version": "v1",
        "enabled": False,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return ProviderRegistry(**defaults)  # type: ignore[arg-type]


class TestProviderRegistryDomain:
    def test_enable_provider(self) -> None:
        provider = _domain_provider()
        provider.enable()
        assert provider.enabled is True

    def test_disable_provider(self) -> None:
        provider = _domain_provider(enabled=True)
        provider.disable()
        assert provider.enabled is False


@pytest.mark.asyncio
class TestProviderRegistryTable:
    async def test_create_provider(self, db_session: AsyncSession) -> None:
        row = ProviderRegistryModel(
            provider_name="story_provider",
            provider_version="v1",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.enabled is False

    async def test_duplicate_version_rejected(self, db_session: AsyncSession) -> None:
        db_session.add(
            ProviderRegistryModel(
                provider_name="story_provider",
                provider_version="v1",
            )
        )
        await db_session.commit()

        db_session.add(
            ProviderRegistryModel(
                provider_name="story_provider",
                provider_version="v1",
            )
        )
        with pytest.raises(IntegrityError):
            await db_session.commit()
        await db_session.rollback()

    async def test_enable_provider(self, db_session: AsyncSession) -> None:
        row = ProviderRegistryModel(
            provider_name="story_provider",
            provider_version="v2",
        )
        db_session.add(row)
        await db_session.commit()

        domain = ProviderRegistry(
            id=row.id,
            provider_name=row.provider_name,
            provider_version=row.provider_version,
            enabled=row.enabled,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        domain.enable()
        row.enabled = domain.enabled
        await db_session.commit()
        await db_session.refresh(row)

        assert row.enabled is True

    async def test_disable_provider(self, db_session: AsyncSession) -> None:
        row = ProviderRegistryModel(
            provider_name="story_provider",
            provider_version="v3",
            enabled=True,
        )
        db_session.add(row)
        await db_session.commit()

        domain = ProviderRegistry(
            id=row.id,
            provider_name=row.provider_name,
            provider_version=row.provider_version,
            enabled=row.enabled,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        domain.disable()
        row.enabled = domain.enabled
        await db_session.commit()
        await db_session.refresh(row)

        assert row.enabled is False

    async def test_different_versions_allowed(self, db_session: AsyncSession) -> None:
        db_session.add(
            ProviderRegistryModel(
                provider_name="story_provider",
                provider_version="v1",
            )
        )
        db_session.add(
            ProviderRegistryModel(
                provider_name="story_provider",
                provider_version="v2",
            )
        )
        await db_session.commit()
