"""Tests for STORY-16 Subscription aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.billing.domain.payment import PaymentProvider
from storyfetch.modules.billing.domain.subscription import (
    Subscription,
    SubscriptionStatus,
    SubscriptionStatusTransitionError,
)
from storyfetch.modules.billing.infrastructure.models.payment import PaymentModel
from storyfetch.modules.billing.infrastructure.models.subscription import SubscriptionModel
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
    db_path = tmp_path / "subscriptions_test.db"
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


def _period(*, month: int) -> tuple[datetime, datetime]:
    year = 2026
    started = datetime(year, month, 1, tzinfo=UTC)
    if month == 12:
        expires = datetime(year + 1, 1, 1, tzinfo=UTC)
    else:
        expires = datetime(year, month + 1, 1, tzinfo=UTC)
    return started, expires


def _domain_subscription(**overrides: object) -> Subscription:
    now = datetime.now(UTC)
    started, expires = _period(month=1)
    defaults: dict[str, object] = {
        "id": 1,
        "user_id": 1,
        "plan_code": "premium_monthly",
        "status": SubscriptionStatus.PENDING,
        "started_at": started,
        "expires_at": expires,
        "source_payment_id": None,
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Subscription(**defaults)  # type: ignore[arg-type]


async def _create_user(session: AsyncSession, telegram_user_id: int) -> UserModel:
    user = UserModel(telegram_user_id=telegram_user_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def _create_payment(session: AsyncSession, user_id: int) -> PaymentModel:
    payment = PaymentModel(
        user_id=user_id,
        provider=PaymentProvider.TELEGRAM_STARS,
        amount=Decimal("100.0000"),
        currency="XTR",
    )
    session.add(payment)
    await session.commit()
    await session.refresh(payment)
    return payment


class TestSubscriptionDomain:
    def test_activate_from_pending(self) -> None:
        sub = _domain_subscription()
        sub.activate()
        assert sub.status == SubscriptionStatus.ACTIVE

    def test_activate_from_suspended(self) -> None:
        sub = _domain_subscription(status=SubscriptionStatus.SUSPENDED)
        sub.activate()
        assert sub.status == SubscriptionStatus.ACTIVE

    def test_expire_active(self) -> None:
        sub = _domain_subscription(status=SubscriptionStatus.ACTIVE)
        sub.expire()
        assert sub.status == SubscriptionStatus.EXPIRED

    def test_cancel_from_pending(self) -> None:
        sub = _domain_subscription()
        sub.cancel()
        assert sub.status == SubscriptionStatus.CANCELLED

    def test_cancel_from_active(self) -> None:
        sub = _domain_subscription(status=SubscriptionStatus.ACTIVE)
        sub.cancel()
        assert sub.status == SubscriptionStatus.CANCELLED

    def test_suspend_active(self) -> None:
        sub = _domain_subscription(status=SubscriptionStatus.ACTIVE)
        sub.suspend()
        assert sub.status == SubscriptionStatus.SUSPENDED

    def test_cannot_expire_pending(self) -> None:
        sub = _domain_subscription()
        with pytest.raises(SubscriptionStatusTransitionError):
            sub.expire()


@pytest.mark.asyncio
class TestSubscriptionTable:
    async def test_create_subscription(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 920001)
        started, expires = _period(month=3)
        row = SubscriptionModel(
            user_id=user.id,
            plan_code="premium_monthly",
            started_at=started,
            expires_at=expires,
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.status == SubscriptionStatus.PENDING

    async def test_payment_linkage(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 920002)
        payment = await _create_payment(db_session, user.id)
        started, expires = _period(month=4)
        row = SubscriptionModel(
            user_id=user.id,
            plan_code="premium_yearly",
            started_at=started,
            expires_at=expires,
            source_payment_id=payment.id,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.source_payment_id == payment.id

    async def test_promo_subscription_without_payment(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 920003)
        started, expires = _period(month=5)
        row = SubscriptionModel(
            user_id=user.id,
            plan_code="beta",
            started_at=started,
            expires_at=expires,
            source_payment_id=None,
        )
        db_session.add(row)
        await db_session.commit()

        assert row.source_payment_id is None

    async def test_overlapping_history_allowed(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 920004)
        jan_start, jan_end = _period(month=1)
        feb_start, feb_end = _period(month=2)

        jan = SubscriptionModel(
            user_id=user.id,
            plan_code="premium_monthly",
            status=SubscriptionStatus.EXPIRED,
            started_at=jan_start,
            expires_at=jan_end,
        )
        feb = SubscriptionModel(
            user_id=user.id,
            plan_code="premium_monthly",
            status=SubscriptionStatus.ACTIVE,
            started_at=feb_start,
            expires_at=feb_end,
        )
        db_session.add_all([jan, feb])
        await db_session.commit()

        result = await db_session.execute(
            select(SubscriptionModel).where(SubscriptionModel.user_id == user.id)
        )
        rows = result.scalars().all()
        assert len(rows) == 2
        statuses = {row.status for row in rows}
        assert SubscriptionStatus.EXPIRED in statuses
        assert SubscriptionStatus.ACTIVE in statuses

    async def test_multiple_active_allowed_at_db_level(self, db_session: AsyncSession) -> None:
        """One ACTIVE per user is a service rule — DB does not enforce it."""
        user = await _create_user(db_session, 920005)
        now = datetime.now(UTC)
        first = SubscriptionModel(
            user_id=user.id,
            plan_code="premium_monthly",
            status=SubscriptionStatus.ACTIVE,
            started_at=now,
            expires_at=now + timedelta(days=30),
        )
        second = SubscriptionModel(
            user_id=user.id,
            plan_code="lifetime",
            status=SubscriptionStatus.ACTIVE,
            started_at=now,
            expires_at=now + timedelta(days=365),
        )
        db_session.add_all([first, second])
        await db_session.commit()

        result = await db_session.execute(
            select(SubscriptionModel).where(
                SubscriptionModel.user_id == user.id,
                SubscriptionModel.status == SubscriptionStatus.ACTIVE,
            )
        )
        assert len(result.scalars().all()) == 2
