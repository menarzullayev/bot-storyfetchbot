"""Account summary service — Settings → Account aggregate."""

from __future__ import annotations

from collections.abc import Callable

from aiogram import Bot

from storyfetch.modules.account.domain.account import (
    ACCOUNT_STATUS_ACTIVE,
    ACCOUNT_STATUS_CHANNEL_GATE_BLOCKED,
    ACCOUNT_STATUS_PREMIUM_EXPIRED,
    AccountPlan,
    AccountSessionStatus,
    AccountSummary,
)
from storyfetch.modules.account.domain.user import UserStatus
from storyfetch.modules.billing.domain.subscription import SubscriptionStatus
from storyfetch.modules.channel_gate.application.channel_gate import ChannelGateService
from storyfetch.modules.session.domain.session import SessionOwnerType, SessionStatus
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.domain.ids import require_id


class AccountService:
    """Build account summary from user, subscription, session, and gate state."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        channel_gate: ChannelGateService,
    ) -> None:
        self._uow_factory = uow_factory
        self._channel_gate = channel_gate

    async def build_summary(
        self,
        *,
        telegram_user_id: int,
        bot: Bot | None = None,
    ) -> AccountSummary:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
            if user is None:
                msg = f"user {telegram_user_id} not found"
                raise LookupError(msg)

            active_subscription = await uow.subscriptions.get_active_subscription(
                require_id(user.id, "user")
            )
            plan = AccountPlan.PREMIUM if active_subscription is not None else AccountPlan.FREE

            subscriptions = await uow.subscriptions.list_by_user(require_id(user.id, "user"))
            has_expired_subscription = any(
                sub.status == SubscriptionStatus.EXPIRED for sub in subscriptions
            )

            sessions = await uow.sessions.list_by_owner(
                SessionOwnerType.USER,
                user.id,
                status=SessionStatus.ACTIVE,
            )
            session_status = (
                AccountSessionStatus.CONNECTED if sessions else AccountSessionStatus.NOT_CONNECTED
            )

        user_status_keys: list[str] = []
        if user.status == UserStatus.ACTIVE:
            user_status_keys.append(ACCOUNT_STATUS_ACTIVE)
        if plan == AccountPlan.FREE and has_expired_subscription:
            user_status_keys.append(ACCOUNT_STATUS_PREMIUM_EXPIRED)
        if bot is not None:
            gate_result = await self._channel_gate.check_user_access(bot, telegram_user_id)
            if not gate_result.allowed:
                user_status_keys.append(ACCOUNT_STATUS_CHANNEL_GATE_BLOCKED)

        return AccountSummary(
            telegram_user_id=user.telegram_user_id,
            username=user.username,
            plan=plan,
            joined_at=user.created_at,
            user_status_keys=tuple(user_status_keys),
            session_status=session_status,
        )
