"""Tests for STORY-13 Watch aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.target.infrastructure.models.target import TargetModel
from storyfetch.modules.watch.domain.watch import Watch, WatchStatus, WatchStatusTransitionError
from storyfetch.modules.watch.infrastructure.models.watch import WatchModel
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
    db_path = tmp_path / "watches_test.db"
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


def _domain_watch(**overrides: object) -> Watch:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "user_id": 1,
        "target_id": 2,
        "last_notified_story_id": 490,
        "status": WatchStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Watch(**defaults)  # type: ignore[arg-type]


async def _create_user(session: AsyncSession, telegram_user_id: int) -> UserModel:
    user = UserModel(telegram_user_id=telegram_user_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def _create_target(session: AsyncSession, telegram_user_id: int) -> TargetModel:
    target = TargetModel(telegram_user_id=telegram_user_id)
    session.add(target)
    await session.commit()
    await session.refresh(target)
    return target


class TestWatchDomain:
    def test_pause_and_activate(self) -> None:
        watch = _domain_watch()
        watch.pause()
        assert watch.status == WatchStatus.PAUSED
        watch.activate()
        assert cast(Any, watch.status) == WatchStatus.ACTIVE

    def test_update_delivery(self) -> None:
        watch = _domain_watch(last_notified_story_id=490)
        watch.update_delivery(500)
        assert watch.last_notified_story_id == 500

    def test_delivery_blocked_when_paused(self) -> None:
        watch = _domain_watch(status=WatchStatus.PAUSED)
        with pytest.raises(WatchStatusTransitionError):
            watch.update_delivery(500)


@pytest.mark.asyncio
class TestWatchTable:
    async def test_create_watch(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900001)
        target = await _create_target(db_session, 900002)
        watch = WatchModel(user_id=user.id, target_id=target.id)
        db_session.add(watch)
        await db_session.commit()

        assert watch.id is not None
        assert cast(Any, watch.status) == WatchStatus.ACTIVE
        assert watch.last_notified_story_id is None

    async def test_duplicate_watch_forbidden(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900010)
        target = await _create_target(db_session, 900011)
        db_session.add(WatchModel(user_id=user.id, target_id=target.id))
        await db_session.commit()

        db_session.add(WatchModel(user_id=user.id, target_id=target.id))
        with pytest.raises(IntegrityError):
            await db_session.commit()
        await db_session.rollback()

    async def test_pause_watch_persistence(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900020)
        target = await _create_target(db_session, 900021)
        watch = WatchModel(user_id=user.id, target_id=target.id, status=WatchStatus.PAUSED)
        db_session.add(watch)
        await db_session.commit()
        await db_session.refresh(watch)

        assert watch.status == WatchStatus.PAUSED

    async def test_delivery_cursor_update(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900030)
        target = await _create_target(db_session, 900031)
        watch = WatchModel(user_id=user.id, target_id=target.id, last_notified_story_id=490)
        db_session.add(watch)
        await db_session.commit()
        await db_session.refresh(watch)

        watch.last_notified_story_id = 500
        await db_session.commit()
        await db_session.refresh(watch)
        assert watch.last_notified_story_id == 500

    async def test_user_cascade_delete(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900040)
        target = await _create_target(db_session, 900041)
        db_session.add(WatchModel(user_id=user.id, target_id=target.id))
        await db_session.commit()

        await db_session.delete(user)
        await db_session.commit()

        result = await db_session.execute(select(WatchModel))
        assert result.scalars().all() == []

    async def test_target_cascade_delete(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 900050)
        target = await _create_target(db_session, 900051)
        db_session.add(WatchModel(user_id=user.id, target_id=target.id))
        await db_session.commit()

        await db_session.delete(target)
        await db_session.commit()

        result = await db_session.execute(select(WatchModel))
        assert result.scalars().all() == []

    async def test_two_users_same_target_different_delivery(self, db_session: AsyncSession) -> None:
        user_a = await _create_user(db_session, 900060)
        user_b = await _create_user(db_session, 900061)
        target = await _create_target(db_session, 900062)
        target.last_story_id = 500
        db_session.add(
            WatchModel(user_id=user_a.id, target_id=target.id, last_notified_story_id=500)
        )
        db_session.add(
            WatchModel(user_id=user_b.id, target_id=target.id, last_notified_story_id=490)
        )
        await db_session.commit()

        result = await db_session.execute(
            select(WatchModel).where(WatchModel.target_id == target.id)
        )
        watches = {w.user_id: w.last_notified_story_id for w in result.scalars().all()}
        assert watches[user_a.id] == 500
        assert watches[user_b.id] == 490
