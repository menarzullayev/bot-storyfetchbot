"""Tests for STORY-10 User aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.domain.user import User, UserStatus, UserStatusTransitionError
from storyfetch.modules.account.infrastructure.models.user import UserModel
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
    db_path = tmp_path / "users_test.db"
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


def _domain_user(*, status: UserStatus = UserStatus.ACTIVE) -> User:
    now = datetime.now(UTC)
    return User(
        id=1,
        telegram_user_id=900001,
        username="alice",
        first_name="Alice",
        last_name=None,
        language="en",
        status=status,
        created_at=now,
        updated_at=now,
    )


class TestUserDomain:
    def test_suspend_active_user(self) -> None:
        user = _domain_user()
        user.suspend()
        assert user.status == UserStatus.SUSPENDED

    def test_ban_user(self) -> None:
        user = _domain_user()
        user.ban()
        assert user.status == UserStatus.BANNED

    def test_activate_suspended_user(self) -> None:
        user = _domain_user(status=UserStatus.SUSPENDED)
        user.activate()
        assert user.status == UserStatus.ACTIVE

    def test_delete_user(self) -> None:
        user = _domain_user()
        user.delete()
        assert user.status == UserStatus.DELETED

    def test_deleted_user_cannot_be_suspended(self) -> None:
        user = _domain_user(status=UserStatus.DELETED)
        with pytest.raises(UserStatusTransitionError):
            user.suspend()

    def test_banned_user_cannot_be_activated(self) -> None:
        user = _domain_user(status=UserStatus.BANNED)
        with pytest.raises(UserStatusTransitionError):
            user.activate()


@pytest.mark.asyncio
class TestUserTable:
    async def test_create_user(self, db_session: AsyncSession) -> None:
        row = UserModel(
            telegram_user_id=1001,
            username="bob",
            first_name="Bob",
            language="en",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.status == UserStatus.ACTIVE
        assert row.language == "en"

    async def test_language_defaults_to_en(self, db_session: AsyncSession) -> None:
        row = UserModel(telegram_user_id=1002)
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.language == "en"

    async def test_duplicate_telegram_user_id_rejected(self, db_session: AsyncSession) -> None:
        db_session.add(UserModel(telegram_user_id=2002, username="one"))
        await db_session.commit()

        db_session.add(UserModel(telegram_user_id=2002, username="two"))
        with pytest.raises(IntegrityError):
            await db_session.commit()
        await db_session.rollback()

    async def test_nullable_username(self, db_session: AsyncSession) -> None:
        row = UserModel(telegram_user_id=3003, username=None, first_name="NoUsername")
        db_session.add(row)
        await db_session.commit()

        assert row.username is None
        assert row.id is not None

    async def test_all_status_values_persist(self, db_session: AsyncSession) -> None:
        for index, status in enumerate(UserStatus):
            row = UserModel(
                telegram_user_id=4000 + index,
                status=status,
            )
            db_session.add(row)
        await db_session.commit()

        result = await db_session.execute(
            select(UserModel).where(UserModel.telegram_user_id >= 4000)
        )
        rows = result.scalars().all()
        assert len(rows) == len(UserStatus)
