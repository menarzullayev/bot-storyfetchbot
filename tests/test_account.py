"""Account service and UI tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from storyfetch.modules.account.application.account import AccountService
from storyfetch.modules.account.domain.account import (
    ACCOUNT_STATUS_ACTIVE,
    ACCOUNT_STATUS_PREMIUM_EXPIRED,
    AccountPlan,
    AccountSessionStatus,
    format_member_since_date,
)
from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.billing.domain.subscription import Subscription, SubscriptionStatus
from storyfetch.modules.channel_gate.application.channel_gate import (
    ChannelGateCheckResult,
    ChannelGateService,
)
from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.presentation.bot.account import build_account_text
from storyfetch.presentation.bot.keyboards.common import (
    SETTINGS_PREMIUM,
    SETTINGS_SESSIONS,
    START_SETTINGS,
    account_keyboard,
)
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.i18n.loader import I18n


@pytest.fixture
async def uow(alembic_db: str) -> UnitOfWork:
    await startup_database(alembic_db)
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.unit_of_work()


def _now() -> datetime:
    return datetime.now(UTC)


def _user(**overrides: object) -> User:
    now = _now()
    data: dict[str, object] = {
        "id": None,
        "telegram_user_id": 1808327630,
        "username": "menarzullayev",
        "first_name": "Test",
        "last_name": None,
        "language": "en",
        "status": UserStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return User(**data)  # type: ignore[arg-type]


@pytest.fixture
def account_service(alembic_db: str) -> AccountService:
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.services.account


@pytest.mark.asyncio
async def test_account_summary_free_without_session(
    uow: UnitOfWork,
    account_service: AccountService,
) -> None:
    async with uow:
        await uow.users.add(_user())
        await uow.commit()

    summary = await account_service.build_summary(telegram_user_id=1808327630)

    assert summary.plan == AccountPlan.FREE
    assert summary.username == "menarzullayev"
    assert ACCOUNT_STATUS_ACTIVE in summary.user_status_keys
    assert summary.session_status == AccountSessionStatus.NOT_CONNECTED
    assert ACCOUNT_STATUS_PREMIUM_EXPIRED not in summary.user_status_keys


@pytest.mark.asyncio
async def test_account_summary_premium_with_session(
    uow: UnitOfWork,
    account_service: AccountService,
) -> None:
    now = _now()
    async with uow:
        user = await uow.users.add(_user())
        await uow.subscriptions.add(
            Subscription(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                plan_code="premium_monthly",
                status=SubscriptionStatus.ACTIVE,
                started_at=now - timedelta(days=1),
                expires_at=now + timedelta(days=29),
                source_payment_id=None,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.sessions.add(
            Session(
                id=None,
                owner_type=SessionOwnerType.USER,
                owner_id=user.id,
                encrypted_session="encrypted-blob",
                risk_tier=SessionRiskTier.NORMAL,
                capabilities=["stories"],
                status=SessionStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    summary = await account_service.build_summary(telegram_user_id=1808327630)

    assert summary.plan == AccountPlan.PREMIUM
    assert ACCOUNT_STATUS_ACTIVE in summary.user_status_keys
    assert summary.session_status == AccountSessionStatus.CONNECTED


@pytest.mark.asyncio
async def test_account_summary_premium_expired(
    uow: UnitOfWork,
    account_service: AccountService,
) -> None:
    now = _now()
    async with uow:
        user = await uow.users.add(_user())
        await uow.subscriptions.add(
            Subscription(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                plan_code="premium_monthly",
                status=SubscriptionStatus.EXPIRED,
                started_at=now - timedelta(days=60),
                expires_at=now - timedelta(days=30),
                source_payment_id=None,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    summary = await account_service.build_summary(telegram_user_id=1808327630)

    assert summary.plan == AccountPlan.FREE
    assert ACCOUNT_STATUS_PREMIUM_EXPIRED in summary.user_status_keys


@pytest.mark.asyncio
async def test_account_summary_channel_gate_blocked(
    uow: UnitOfWork,
) -> None:
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    channel_gate = AsyncMock(spec=ChannelGateService)
    channel_gate.check_user_access = AsyncMock(
        return_value=ChannelGateCheckResult(allowed=False, missing_gates=[])
    )
    service = AccountService(container.unit_of_work, channel_gate)

    async with uow:
        await uow.users.add(_user())
        await uow.commit()

    summary = await service.build_summary(
        telegram_user_id=1808327630,
        bot=AsyncMock(),
    )

    assert "account-status-channel-gate-blocked" in summary.user_status_keys


def test_format_member_since_date_locale() -> None:
    moment = datetime(2026, 6, 16, 15, 30, tzinfo=UTC)
    assert format_member_since_date(moment, "en") == "16 Jun 2026"
    assert format_member_since_date(moment, "uz") == "16 iyn 2026"
    assert format_member_since_date(moment, "ru") == "16 июн 2026"


def test_build_account_text_renders_summary() -> None:
    i18n = I18n(default_locale="en")
    now = datetime(2026, 6, 16, 15, 30, tzinfo=UTC)
    from storyfetch.modules.account.domain.account import AccountSummary

    summary = AccountSummary(
        telegram_user_id=1808327630,
        username="menarzullayev",
        plan=AccountPlan.FREE,
        joined_at=now,
        user_status_keys=(ACCOUNT_STATUS_ACTIVE,),
        session_status=AccountSessionStatus.NOT_CONNECTED,
    )
    text = build_account_text(i18n.t, summary, locale="en")

    assert "@menarzullayev" in text
    assert "Free" in text
    assert "16 Jun 2026" in text
    assert "Active" in text
    assert "Not connected" in text
    assert "ID: 1808327630" in text
    assert "2026-06-16T" not in text
    assert "• " not in text
    # Active status gets the check icon, not the warning icon.
    assert "⚠️" not in text
    # Free plan gets no premium star badge.
    assert "⭐️" not in text
    # Session not connected renders as locked.
    assert "🔒" in text


def test_build_account_text_flags_non_active_status_and_premium() -> None:
    from storyfetch.modules.account.domain.account import (
        ACCOUNT_STATUS_PREMIUM_EXPIRED,
        AccountSummary,
    )

    i18n = I18n(default_locale="en")
    now = datetime(2026, 6, 16, 15, 30, tzinfo=UTC)
    summary = AccountSummary(
        telegram_user_id=1808327630,
        username="menarzullayev",
        plan=AccountPlan.PREMIUM,
        joined_at=now,
        user_status_keys=(ACCOUNT_STATUS_PREMIUM_EXPIRED,),
        session_status=AccountSessionStatus.CONNECTED,
    )

    text = build_account_text(i18n.t, summary, locale="en")

    assert "⚠️" in text  # non-active status reads as a warning
    assert "⭐️" in text  # premium plan gets the star badge
    assert "🔓" in text  # connected session renders as unlocked


def test_account_keyboard_routing() -> None:
    kb = account_keyboard(
        sessions_label="Sessions",
        premium_label="Premium",
        back_label="Back",
    )
    assert kb.inline_keyboard[0][0].callback_data == SETTINGS_SESSIONS
    assert kb.inline_keyboard[0][1].callback_data == SETTINGS_PREMIUM
    assert kb.inline_keyboard[1][0].callback_data == START_SETTINGS
