"""Tests for STORY-15 Payment aggregate."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.billing.domain.payment import (
    Payment,
    PaymentProvider,
    PaymentStatus,
    PaymentStatusTransitionError,
)
from storyfetch.modules.billing.infrastructure.models.payment import PaymentModel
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
    db_path = tmp_path / "payments_test.db"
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


def _domain_payment(**overrides: object) -> Payment:
    now = datetime.now(UTC)
    defaults: dict[str, object] = {
        "id": 1,
        "user_id": 1,
        "provider": PaymentProvider.P2P,
        "amount": Decimal("99000.0000"),
        "currency": "UZS",
        "status": PaymentStatus.PENDING,
        "external_reference": "p2p-ref-1",
        "metadata": {"card_last4": "1234"},
        "created_at": now,
        "updated_at": now,
    }
    defaults.update(overrides)
    return Payment(**defaults)  # type: ignore[arg-type]


async def _create_user(session: AsyncSession, telegram_user_id: int) -> UserModel:
    user = UserModel(telegram_user_id=telegram_user_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


class TestPaymentDomain:
    def test_p2p_verify_then_complete(self) -> None:
        payment = _domain_payment(provider=PaymentProvider.P2P)
        payment.verify()
        assert payment.status == PaymentStatus.VERIFIED
        payment.complete()
        assert cast(Any, payment.status) == PaymentStatus.COMPLETED

    def test_stars_pending_to_complete(self) -> None:
        payment = _domain_payment(provider=PaymentProvider.TELEGRAM_STARS)
        payment.complete()
        assert cast(Any, payment.status) == PaymentStatus.COMPLETED

    def test_fail_from_pending(self) -> None:
        payment = _domain_payment()
        payment.fail()
        assert payment.status == PaymentStatus.FAILED

    def test_expire_pending_only(self) -> None:
        payment = _domain_payment()
        payment.expire()
        assert payment.status == PaymentStatus.EXPIRED

    def test_cannot_verify_completed(self) -> None:
        payment = _domain_payment(status=PaymentStatus.COMPLETED)
        with pytest.raises(PaymentStatusTransitionError):
            payment.verify()


@pytest.mark.asyncio
class TestPaymentTable:
    async def test_create_payment(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 910001)
        row = PaymentModel(
            user_id=user.id,
            provider=PaymentProvider.TELEGRAM_STARS,
            amount=Decimal("100.0000"),
            currency="XTR",
        )
        db_session.add(row)
        await db_session.commit()

        assert row.id is not None
        assert row.status == PaymentStatus.PENDING

    async def test_all_providers_persist(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 910002)
        for index, provider in enumerate(PaymentProvider):
            db_session.add(
                PaymentModel(
                    user_id=user.id,
                    provider=provider,
                    amount=Decimal(f"{index + 1}.0000"),
                    currency="USD",
                )
            )
        await db_session.commit()

    async def test_metadata_persistence(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 910003)
        meta = {"card_last4": "1234", "message_id": 456}
        row = PaymentModel(
            user_id=user.id,
            provider=PaymentProvider.CLICK,
            amount=Decimal("50000.0000"),
            currency="UZS",
            metadata_json=meta,
        )
        db_session.add(row)
        await db_session.commit()
        await db_session.refresh(row)

        assert row.metadata_json == meta

    async def test_external_reference_lookup(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 910004)
        ref = "click-txn-abc123"
        db_session.add(
            PaymentModel(
                user_id=user.id,
                provider=PaymentProvider.CLICK,
                amount=Decimal("1000.0000"),
                currency="UZS",
                external_reference=ref,
            )
        )
        await db_session.commit()

        result = await db_session.execute(
            select(PaymentModel).where(PaymentModel.external_reference == ref)
        )
        found = result.scalar_one()
        assert found.provider == PaymentProvider.CLICK

    async def test_multiple_payments_per_user(self, db_session: AsyncSession) -> None:
        user = await _create_user(db_session, 910005)
        for i in range(3):
            db_session.add(
                PaymentModel(
                    user_id=user.id,
                    provider=PaymentProvider.P2P,
                    amount=Decimal("100.0000"),
                    currency="UZS",
                    external_reference=f"ref-{i}",
                )
            )
        await db_session.commit()

        result = await db_session.execute(
            select(PaymentModel).where(PaymentModel.user_id == user.id)
        )
        assert len(result.scalars().all()) == 3
