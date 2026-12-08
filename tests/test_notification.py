"""Tests for STORY-18 Notification aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.notification.domain.notification import (
    Notification,
    NotificationStatus,
    NotificationStatusTransitionError,
)
from storyfetch.modules.notification.infrastructure.models.notification import NotificationModel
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
    db_path = tmp_path / "notifications_test.db"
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


def _domain_notification(**overrides: object) -> Notification:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "user_id": 1,
        "type": "story_ready",
        "payload": {"story_id": 42},
        "status": NotificationStatus.PENDING,
        "sent_at": None,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Notification(**defaults)  # type: ignore[arg-type]


async def _create_user(session: AsyncSession, telegram_user_id: int) -> UserModel:
    user = UserModel(telegram_user_id=telegram_user_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


class TestNotificationDomain:
    def test_mark_sent(self) -> None:
        notification = _domain_notification()
        notification.mark_sent()
        assert notification.status == NotificationStatus.SENT
        assert notification.sent_at is not None

    def test_mark_failed(self) -> None:
        notification = _domain_notification()
        notification.mark_failed()
        assert notification.status == NotificationStatus.FAILED

    def test_cannot_mark_sent_twice(self) -> None:
        notification = _domain_notification(status=NotificationStatus.SENT)
        with pytest.raises(NotificationStatusTransitionError):
            notification.mark_sent()


@pytest.mark.asyncio
class TestNotificationTable:
    async def test_create_notification(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 940001)
        row = NotificationModel(
            user_id=user.id,
            type="watch_alert",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.status == NotificationStatus.PENDING

    async def test_mark_sent(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 940002)
        row = NotificationModel(
            user_id=user.id,
            type="story_ready",
        )
        db_session.add(row)
        await db_session.commit()

        domain = Notification(
            id=row.id,
            user_id=row.user_id,
            type=row.type,
            payload=row.payload_json,
            status=row.status,
            sent_at=row.sent_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        domain.mark_sent()
        row.status = domain.status
        row.sent_at = domain.sent_at
        await db_session.commit()
        await db_session.refresh(row)

        assert row.status == NotificationStatus.SENT
        assert row.sent_at is not None

    async def test_mark_failed(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 940003)
        row = NotificationModel(
            user_id=user.id,
            type="payment_receipt",
        )
        db_session.add(row)
        await db_session.commit()

        domain = Notification(
            id=row.id,
            user_id=row.user_id,
            type=row.type,
            payload=row.payload_json,
            status=row.status,
            sent_at=row.sent_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        domain.mark_failed()
        row.status = domain.status
        await db_session.commit()
        await db_session.refresh(row)

        assert row.status == NotificationStatus.FAILED

    async def test_payload_persistence(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 940004)
        payload = {"story_id": 99, "target_username": "alice"}
        row = NotificationModel(
            user_id=user.id,
            type="story_ready",
            payload_json=payload,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.payload_json == payload
