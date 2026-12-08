"""Tests for extended Telegram user bootstrap (variant D)."""

from __future__ import annotations

import pytest

from storyfetch.modules.account.application.user_bootstrap import UserBootstrapService
from storyfetch.modules.account.domain.user_snapshot import TelegramUserSnapshot
from storyfetch.presentation.bot.telegram_user import (
    normalize_start_payload,
    telegram_user_snapshot,
)
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database


class _FakeTelegramUser:
    def __init__(self, **kwargs: object) -> None:
        self.id = kwargs.get("id", 700001)
        self.username = kwargs.get("username", "tester")
        self.first_name = kwargs.get("first_name", "Test")
        self.last_name = kwargs.get("last_name")
        self.language_code = kwargs.get("language_code", "en")
        self.is_bot = kwargs.get("is_bot", False)
        self.is_premium = kwargs.get("is_premium", True)
        self.added_to_attachment_menu = kwargs.get("added_to_attachment_menu", False)


@pytest.fixture
async def bootstrap(alembic_db: str) -> UserBootstrapService:
    await startup_database(alembic_db)
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return UserBootstrapService(settings, container.unit_of_work)


def test_normalize_start_payload() -> None:
    assert normalize_start_payload("  ref_abc  ") == "ref_abc"
    assert normalize_start_payload("   ") is None
    assert normalize_start_payload(None) is None
    assert len(normalize_start_payload("x" * 100) or "") == 64


def test_telegram_user_snapshot_maps_fields() -> None:
    snap = telegram_user_snapshot(
        _FakeTelegramUser(),  # type: ignore[arg-type]
        start_payload="promo2026",
    )
    assert snap.telegram_user_id == 700001
    assert snap.language_code == "en"
    assert snap.is_premium is True
    assert snap.start_payload == "promo2026"


@pytest.mark.asyncio
async def test_ensure_user_persists_extended_profile(bootstrap: UserBootstrapService) -> None:
    snapshot = TelegramUserSnapshot(
        telegram_user_id=880001,
        username="alice",
        first_name="Alice",
        last_name="A",
        language_code="uz-UZ",
        is_bot=False,
        is_premium=True,
        added_to_attachment_menu=False,
        start_payload="campaign_x",
    )
    created = await bootstrap.ensure_user(snapshot, language="uz")
    assert created.id is not None
    assert created.language == "uz"
    assert created.language_code == "uz-UZ"
    assert created.is_premium is True
    assert created.last_start_payload == "campaign_x"
    assert created.first_start_payload == "campaign_x"
    assert created.last_seen_at is not None

    updated = await bootstrap.ensure_user(
        TelegramUserSnapshot(
            telegram_user_id=880001,
            username="alice2",
            first_name="Alice",
            last_name="A",
            language_code="en",
            is_bot=False,
            is_premium=False,
            added_to_attachment_menu=True,
            start_payload="campaign_y",
        )
    )
    assert updated.username == "alice2"
    assert updated.language == "uz"
    assert updated.language_code == "en"
    assert updated.is_premium is False
    assert updated.added_to_attachment_menu is True
    assert updated.last_start_payload == "campaign_y"
    assert updated.first_start_payload == "campaign_x"
