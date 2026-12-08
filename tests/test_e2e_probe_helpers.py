"""E2E probe helper tests."""

from __future__ import annotations

from storyfetch.runtime.diagnostics.e2e_probe import keyboard_has_callback


def test_keyboard_has_callback_true() -> None:
    msg = {
        "inline_keyboard": [
            [{"text": "Settings", "callback_data": "start:settings"}],
            [{"text": "Language", "callback_data": "settings:language"}],
        ]
    }
    assert keyboard_has_callback(msg, "settings:language") is True
    assert keyboard_has_callback(msg, "start:language") is False


def test_keyboard_has_callback_empty() -> None:
    assert keyboard_has_callback({}, "settings:language") is False
