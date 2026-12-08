"""Fluent i18n loader tests."""

from __future__ import annotations

from storyfetch.shared.i18n.loader import I18n


def test_i18n_resolves_all_locales() -> None:
    i18n = I18n(default_locale="en")
    for locale in ("uz", "ru", "en"):
        text = i18n.t("help-text", locale=locale)
        assert "/watch" in text
        assert "/story" in text


def test_i18n_interpolation() -> None:
    from storyfetch.presentation.bot.copy.welcome import build_start_welcome

    i18n = I18n(default_locale="en")
    text = build_start_welcome(i18n.t, name="Alice")
    assert "Alice" in text
    assert "<tg-emoji emoji-id=" in text
    assert "Supported:" in text
    assert "Private stories require a connected Telegram session" in text
    assert "Send @username — get their stories" in text
    assert "Watch — get new stories automatically" not in text
    assert "Premium unlocks unlimited downloads" not in text


def test_start_welcome_adr038_copy_all_locales() -> None:
    i18n = I18n(default_locale="uz")
    markers = {
        "uz": (
            "Shuningdek qo'llab-quvvatlanadi",
            "@username yuboring",
            "Access private stories",
        ),
        "ru": (
            "Также поддерживается",
            "Отправьте @username",
            "Access private stories",
        ),
        "en": (
            "Also supported:",
            "Send @username — get their stories",
            "Access private stories",
        ),
    }
    for locale, phrases in markers.items():
        text = i18n.t("start-welcome", locale=locale, name="Test")
        for phrase in phrases:
            assert phrase in text, f"{locale}: missing {phrase!r}"
