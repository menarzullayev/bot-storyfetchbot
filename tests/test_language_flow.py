"""ADR-039 language picker keyboard layout."""

from __future__ import annotations

from typing import Any

from storyfetch.presentation.bot.emojis.catalog import emoji_icon_id
from storyfetch.presentation.bot.keyboards.common import language_keyboard
from storyfetch.presentation.bot.onboarding import build_language_picker_markup


def test_language_keyboard_vertical_layout() -> None:
    kb = language_keyboard({"uz": "UZ", "ru": "RU", "en": "EN"})
    rows = kb.inline_keyboard
    assert len(rows) == 3
    assert rows[0][0].callback_data == "lang:uz"
    assert rows[1][0].callback_data == "lang:ru"
    assert rows[2][0].callback_data == "lang:en"


def test_language_keyboard_from_settings_has_back() -> None:
    def t(key: str, **_: Any) -> str:
        return {
            "button-language-uz": "UZ",
            "button-language-ru": "RU",
            "button-language-en": "EN",
            "button-back": "Back",
        }[key]

    kb = build_language_picker_markup(t, from_settings=True)
    rows = kb.inline_keyboard
    # locales: uz/ru/en/tg + Back => 5 rows
    assert len(rows) == 5
    assert rows[4][0].callback_data == "start:settings"
    assert rows[4][0].icon_custom_emoji_id == emoji_icon_id("⬅️")
