"""Tests for STORY-11 Session aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
    SessionStatusTransitionError,
    SessionValidationError,
    validate_ownership,
)
from storyfetch.modules.session.infrastructure.models.session import SessionModel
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

ENCRYPTED_BLOB = "enc:v1:fake-ciphertext-for-tests-only"


@pytest.fixture
def alembic_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Config, str]:
    db_path = tmp_path / "sessions_test.db"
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


def _domain_session(**overrides: object) -> Session:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "owner_type": SessionOwnerType.USER,
        "owner_id": 10,
        "encrypted_session": ENCRYPTED_BLOB,
        "risk_tier": SessionRiskTier.NORMAL,
        "capabilities": ["download", "watch"],
        "status": SessionStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Session(**defaults)  # type: ignore[arg-type]


class TestSessionDomain:
    def test_user_owner_requires_owner_id(self) -> None:
        with pytest.raises(SessionValidationError):
            validate_ownership(SessionOwnerType.USER, None)

    def test_shared_owner_requires_null_owner_id(self) -> None:
        with pytest.raises(SessionValidationError):
            validate_ownership(SessionOwnerType.SHARED, 1)

    def test_cooldown_and_activate(self) -> None:
        session = _domain_session()
        session.enter_cooldown()
        assert session.status == SessionStatus.COOLDOWN
        session.activate()
        assert cast(Any, session.status) == SessionStatus.ACTIVE

    def test_invalidate_session(self) -> None:
        session = _domain_session()
        session.invalidate()
        assert session.status == SessionStatus.INVALID

    def test_invalid_session_cannot_activate(self) -> None:
        session = _domain_session(status=SessionStatus.INVALID)
        with pytest.raises(SessionStatusTransitionError):
            session.activate()

    def test_set_risk_tier(self) -> None:
        session = _domain_session()
        session.set_risk_tier(SessionRiskTier.TRUSTED)
        assert session.risk_tier == SessionRiskTier.TRUSTED

    def test_empty_encrypted_session_rejected(self) -> None:
        with pytest.raises(SessionValidationError):
            _domain_session(encrypted_session="  ")


@pytest.mark.asyncio
class TestSessionTable:
    async def _create_user(self, db_session: AsyncSession, telegram_user_id: int) -> UserModel:
        user = UserModel(telegram_user_id=telegram_user_id)
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return user

    async def test_create_user_owned_session(self, db_session: AsyncSession) -> None:
        user = await self._create_user(db_session, 5001)
        row = SessionModel(
            owner_type=SessionOwnerType.USER,
            owner_id=user.id,
            encrypted_session=ENCRYPTED_BLOB,
            capabilities=["download", "profile"],
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.owner_type == SessionOwnerType.USER
        assert row.status == SessionStatus.ACTIVE
        assert row.risk_tier == SessionRiskTier.NORMAL

    async def test_create_shared_session(self, db_session: AsyncSession) -> None:
        row = SessionModel(
            owner_type=SessionOwnerType.SHARED,
            owner_id=None,
            encrypted_session=ENCRYPTED_BLOB,
            risk_tier=SessionRiskTier.TRUSTED,
        )
        db_session.add(row)
        await db_session.commit()

        assert row.owner_id is None
        assert row.owner_type == SessionOwnerType.SHARED

    async def test_capabilities_persistence(self, db_session: AsyncSession) -> None:
        row = SessionModel(
            owner_type=SessionOwnerType.SHARED,
            encrypted_session=ENCRYPTED_BLOB,
            capabilities=["download", "watch", "profile"],
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.capabilities == ["download", "watch", "profile"]

        result = await db_session.execute(select(SessionModel).where(SessionModel.id == row.id))
        loaded = result.scalar_one()
        assert loaded.capabilities == ["download", "watch", "profile"]

    async def test_all_status_and_risk_tier_values_persist(self, db_session: AsyncSession) -> None:
        index = 0
        for status in SessionStatus:
            for tier in SessionRiskTier:
                db_session.add(
                    SessionModel(
                        owner_type=SessionOwnerType.SHARED,
                        encrypted_session=f"{ENCRYPTED_BLOB}:{index}",
                        status=status,
                        risk_tier=tier,
                    )
                )
                index += 1
        await db_session.commit()

        result = await db_session.execute(select(SessionModel))
        assert len(result.scalars().all()) == len(SessionStatus) * len(SessionRiskTier)
