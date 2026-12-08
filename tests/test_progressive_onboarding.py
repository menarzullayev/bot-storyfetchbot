"""Progressive onboarding service tests."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.onboarding.application.progressive_onboarding import (
    ProgressiveOnboardingService,
)
from storyfetch.shared.i18n.loader import I18n


def _user(*, first_download_at: datetime | None = None) -> User:
    now = datetime.now(UTC)
    return User(
        id=1,
        telegram_user_id=42,
        username="alice",
        first_name="Alice",
        last_name=None,
        language="en",
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
        first_download_at=first_download_at,
    )


@pytest.mark.asyncio
async def test_maybe_notify_after_download_sends_once() -> None:
    user = _user()
    uow = MagicMock()
    uow.users.get_by_telegram_user_id = AsyncMock(return_value=user)
    uow.users.save = AsyncMock(return_value=user)
    uow.commit = AsyncMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)

    notifier = AsyncMock()
    service = ProgressiveOnboardingService(lambda: uow, notifier, I18n(default_locale="en"))

    sent = await service.maybe_notify_after_download(
        telegram_user_id=42,
        target_username="targetuser",
    )

    assert sent is True
    notifier.send_message.assert_awaited_once()
    assert user.first_download_at is not None


@pytest.mark.asyncio
async def test_maybe_notify_after_download_skips_when_already_downloaded() -> None:
    user = _user(first_download_at=datetime.now(UTC))
    uow = MagicMock()
    uow.users.get_by_telegram_user_id = AsyncMock(return_value=user)
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)

    notifier = AsyncMock()
    service = ProgressiveOnboardingService(lambda: uow, notifier, I18n(default_locale="en"))

    sent = await service.maybe_notify_after_download(
        telegram_user_id=42,
        target_username="targetuser",
    )

    assert sent is False
    notifier.send_message.assert_not_awaited()
