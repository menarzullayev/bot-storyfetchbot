"""Welcome copy builder tests."""

from __future__ import annotations

from storyfetch.bot.copy.welcome import build_start_welcome
from storyfetch.i18n.loader import I18n


def test_build_start_welcome_includes_section_tg_emoji() -> None:
    i18n = I18n(default_locale="en")
    text = build_start_welcome(i18n.t, name="Alice", is_returning=False)
    assert "Alice" in text
    assert "<tg-emoji emoji-id=" in text
    assert "Supported:" in text
    assert "• @username" in text
    assert "Send @username — get their stories" in text
    assert "connected Telegram session" in text
    assert "Watch — get new stories automatically" not in text
    assert "Premium unlocks unlimited downloads" not in text


def test_start_welcome_fragments_all_locales() -> None:
    i18n = I18n(default_locale="en")
    for locale in ("uz", "ru", "en"):
        text = build_start_welcome(
            lambda key, **kw: i18n.t(key, locale=locale, **kw),  # noqa: B023 - used immediately
            name="Test",
            is_returning=False,
        )
        assert "Test" in text
        assert "<tg-emoji emoji-id=" in text
