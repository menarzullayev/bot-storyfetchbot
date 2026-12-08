"""Emoji catalog and H onboarding keyboard tests."""

from __future__ import annotations

from typing import Any

import pytest

from storyfetch.presentation.bot.emojis.catalog import (
    build_inline_button,
    clear_catalog_cache,
    emoji_icon_id,
    ui_icon_id,
    ui_style,
)
from storyfetch.presentation.bot.keyboards.common import start_action_keyboard
from storyfetch.shared.i18n.telegram_locale import resolve_locale_from_telegram


def test_restricted_emoji_catalog_has_login_icon() -> None:
    assert emoji_icon_id("🔐") is not None


def test_ui_login_has_primary_style_and_icon() -> None:
    assert ui_style("login") == "primary"
    assert ui_icon_id("login") is not None


def test_ui_language_uses_globe_alt() -> None:
    assert ui_icon_id("language") == emoji_icon_id("🌍")


def test_ui_updates_has_icon() -> None:
    assert ui_icon_id("updates") is not None
    assert ui_icon_id("updates") == emoji_icon_id("📣")


def test_admin_override_by_ui_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_overrides() -> dict[str, Any]:
        return {"by_alt": {}, "by_ui_key": {"language": "9999999999999999999"}}

    monkeypatch.setattr("storyfetch.presentation.bot.emojis.catalog.load_overrides", fake_overrides)
    clear_catalog_cache()
    assert ui_icon_id("language") == "9999999999999999999"


def test_build_inline_button_with_style() -> None:
    btn = build_inline_button("Login", callback_data="start:login", ui_key="login")
    assert btn.style == "primary"
    assert btn.icon_custom_emoji_id is not None


def test_ui_also_supported_has_link_icon() -> None:
    assert ui_icon_id("also_supported") is not None
    assert ui_icon_id("also_supported") == emoji_icon_id("🔗")


def test_start_action_keyboard_layout() -> None:
    kb = start_action_keyboard(
        private_stories_label="Access private stories",
        help_label="Help",
        settings_label="Settings",
        updates_label="Updates",
        updates_url="https://t.me/example",
    )
    rows = kb.inline_keyboard
    assert len(rows) == 3
    assert rows[0][0].callback_data == "start:login"
    assert rows[0][0].style == "primary"
    assert rows[1][0].callback_data == "start:help"
    assert rows[1][1].callback_data == "start:settings"
    assert rows[2][0].url == "https://t.me/example"
    assert rows[2][0].icon_custom_emoji_id is not None


def test_resolve_locale_from_telegram() -> None:
    assert resolve_locale_from_telegram("ru") == "ru"
    assert resolve_locale_from_telegram("en-US") == "en"
    assert resolve_locale_from_telegram("de") == "uz"
    assert resolve_locale_from_telegram(None) == "uz"
