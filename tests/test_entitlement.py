"""Tests for STORY-17 Entitlement aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.billing.domain.entitlement import Entitlement
from storyfetch.modules.billing.infrastructure.models.entitlement import EntitlementModel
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
    db_path = tmp_path / "entitlements_test.db"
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


def _domain_entitlement(**overrides: object) -> Entitlement:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "user_id": 1,
        "key": "downloads_per_day",
        "value": "50",
        "expires_at": now + timedelta(days=30),
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Entitlement(**defaults)  # type: ignore[arg-type]


async def _create_user(session: AsyncSession, telegram_user_id: int) -> UserModel:
    user = UserModel(telegram_user_id=telegram_user_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


class TestEntitlementDomain:
    def test_active_when_not_expired(self) -> None:
        entitlement = _domain_entitlement()
        assert entitlement.is_active() is True

    def test_active_when_no_expiry(self) -> None:
        entitlement = _domain_entitlement(expires_at=None)
        assert entitlement.is_active() is True

    def test_expired_entitlement(self) -> None:
        past = datetime.now(UTC) - timedelta(hours=1)
        entitlement = _domain_entitlement(expires_at=past)
        assert entitlement.is_active() is False

    def test_revoke_sets_expiry(self) -> None:
        entitlement = _domain_entitlement(expires_at=None)
        entitlement.revoke()
        assert entitlement.is_active() is False


@pytest.mark.asyncio
class TestEntitlementTable:
    async def test_create_entitlement(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 930001)
        row = EntitlementModel(
            user_id=user.id,
            key="premium_access",
            value="true",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None

    async def test_expired_entitlement(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 930002)
        past = datetime.now(UTC) - timedelta(days=1)
        row = EntitlementModel(
            user_id=user.id,
            key="watch_slots",
            value="3",
            expires_at=past,
        )
        db_session.add(row)
        await db_session.commit()

        domain = Entitlement(
            id=row.id,
            user_id=row.user_id,
            key=row.key,
            value=row.value,
            expires_at=row.expires_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        assert domain.is_active() is False

    async def test_active_entitlement(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 930003)
        future = datetime.now(UTC) + timedelta(days=7)
        row = EntitlementModel(
            user_id=user.id,
            key="priority_queue",
            value="1",
            expires_at=future,
        )
        db_session.add(row)
        await db_session.commit()

        domain = Entitlement(
            id=row.id,
            user_id=row.user_id,
            key=row.key,
            value=row.value,
            expires_at=row.expires_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        assert domain.is_active() is True

    async def test_multiple_entitlements_per_user(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 930004)
        keys = ["downloads_per_day", "watch_slots", "shared_pool_access"]
        for key in keys:
            db_session.add(
                EntitlementModel(
                    user_id=user.id,
                    key=key,
                    value="10",
                )
            )
        await db_session.commit()

        result = await db_session.execute(
            select(EntitlementModel).where(EntitlementModel.user_id == user.id)
        )
        assert len(result.scalars().all()) == 3

    async def test_user_id_key_index_lookup(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 930005)
        db_session.add(
            EntitlementModel(
                user_id=user.id,
                key="downloads_per_day",
                value="100",
            )
        )
        await db_session.commit()

        result = await db_session.execute(
            select(EntitlementModel).where(
                EntitlementModel.user_id == user.id,
                EntitlementModel.key == "downloads_per_day",
            )
        )
        found = result.scalar_one()
        assert found.value == "100"
