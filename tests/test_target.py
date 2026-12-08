"""Tests for STORY-12 Target aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.target.domain.target import (
    Target,
    TargetEntityType,
    TargetStatus,
    TargetStatusTransitionError,
)
from storyfetch.modules.target.infrastructure.models.target import TargetModel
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
    db_path = tmp_path / "targets_test.db"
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


def _domain_target(**overrides: object) -> Target:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "entity_type": TargetEntityType.TELEGRAM_USER,
        "telegram_user_id": 700001,
        "username": "watch_me",
        "title": None,
        "last_story_id": None,
        "last_story_date": None,
        "last_check_at": None,
        "status": TargetStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Target(**defaults)  # type: ignore[arg-type]


class TestTargetDomain:
    def test_disable_and_activate(self) -> None:
        target = _domain_target()
        target.disable()
        assert target.status == TargetStatus.DISABLED
        target.activate()
        assert cast(Any, target.status) == TargetStatus.ACTIVE

    def test_delete_target(self) -> None:
        target = _domain_target()
        target.delete()
        assert target.status == TargetStatus.DELETED

    def test_deleted_target_cannot_disable(self) -> None:
        target = _domain_target(status=TargetStatus.DELETED)
        with pytest.raises(TargetStatusTransitionError):
            target.disable()

    def test_polling_state_update(self) -> None:
        target = _domain_target()
        checked = datetime.now(UTC)
        target.update_polling_state(
            last_story_id=42,
            last_story_date=checked,
            last_check_at=checked,
        )
        assert target.last_story_id == 42
        assert target.last_check_at == checked

    def test_polling_blocked_when_disabled(self) -> None:
        target = _domain_target(status=TargetStatus.DISABLED)
        with pytest.raises(TargetStatusTransitionError):
            target.update_polling_state(last_check_at=datetime.now(UTC))


@pytest.mark.asyncio
class TestTargetTable:
    async def test_create_target(self, db_session: AsyncSession) -> None:
        row = TargetModel(
            telegram_user_id=800001,
            username="target_user",
            title="Target User",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.entity_type == TargetEntityType.TELEGRAM_USER
        assert row.status == TargetStatus.ACTIVE

    async def test_duplicate_entity_identity_rejected(self, db_session: AsyncSession) -> None:
        db_session.add(
            TargetModel(
                entity_type=TargetEntityType.TELEGRAM_USER,
                telegram_user_id=800002,
                username="first",
            )
        )
        await db_session.commit()

        db_session.add(
            TargetModel(
                entity_type=TargetEntityType.TELEGRAM_USER,
                telegram_user_id=800002,
                username="second",
            )
        )
        with pytest.raises(IntegrityError):
            await db_session.commit()
        await db_session.rollback()

    async def test_same_id_different_entity_type_allowed(self, db_session: AsyncSession) -> None:
        telegram_id = 800003
        db_session.add(
            TargetModel(
                entity_type=TargetEntityType.TELEGRAM_USER,
                telegram_user_id=telegram_id,
            )
        )
        db_session.add(
            TargetModel(
                entity_type=TargetEntityType.TELEGRAM_CHANNEL,
                telegram_user_id=telegram_id,
            )
        )
        await db_session.commit()

    async def test_nullable_username(self, db_session: AsyncSession) -> None:
        row = TargetModel(telegram_user_id=800004, username=None, title=None)
        db_session.add(row)
        await db_session.commit()

        assert row.username is None
        assert row.title is None

    async def test_polling_state_persistence(self, db_session: AsyncSession) -> None:
        checked = datetime.now(UTC)
        row = TargetModel(
            telegram_user_id=800005,
            last_story_id=99,
            last_story_date=checked,
            last_check_at=checked,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.last_story_id == 99
        stored_check = row.last_check_at
        assert stored_check is not None
        if stored_check.tzinfo is None:
            stored_check = stored_check.replace(tzinfo=UTC)
        assert stored_check == checked
