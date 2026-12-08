"""Unit tests for E2E probe helpers."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from storyfetch.runtime.diagnostics.e2e_probe import (
    count_custom_emoji_entities,
    filter_outgoing_messages_for_chat,
    filter_updates_for_user,
    load_captured_outgoing_messages,
    load_captured_updates,
    serialize_pyrogram_message,
)


def test_serialize_pyrogram_message_inline_keyboard() -> None:
    button = SimpleNamespace(
        text="Login",
        callback_data="start:login",
        url=None,
        icon_custom_emoji_id="123",
        style="primary",
    )
    markup = SimpleNamespace(inline_keyboard=[[button]])
    msg = SimpleNamespace(
        id=42,
        date="2026-06-16",
        text="Welcome",
        caption=None,
        from_user=SimpleNamespace(id=999, is_bot=True, username="StoryFetchBot", first_name="Bot"),
        reply_markup=markup,
    )

    data = serialize_pyrogram_message(msg)

    assert data["id"] == 42
    assert data["text"] == "Welcome"
    assert data["inline_keyboard"] == [
        [
            {
                "text": "Login",
                "callback_data": "start:login",
                "icon_custom_emoji_id": "123",
                "style": "primary",
            }
        ]
    ]
    assert data["inline_keyboard_row_count"] == 1


def test_serialize_pyrogram_message_inline_keyboard_multi_row() -> None:
    """ADR-038 welcome: 3 rows — login; help+language; updates."""
    login = SimpleNamespace(
        text="Access private stories",
        callback_data="start:login",
        url=None,
        icon_custom_emoji_id=None,
        style="primary",
    )
    help_btn = SimpleNamespace(
        text="Help",
        callback_data="start:help",
        url=None,
        icon_custom_emoji_id=None,
        style=None,
    )
    language = SimpleNamespace(
        text="Language",
        callback_data="start:language",
        url=None,
        icon_custom_emoji_id=None,
        style=None,
    )
    updates = SimpleNamespace(
        text="Updates",
        callback_data=None,
        url="https://t.me/storyfetch",
        icon_custom_emoji_id=None,
        style=None,
    )
    markup = SimpleNamespace(
        inline_keyboard=[
            [login],
            [help_btn, language],
            [updates],
        ]
    )
    msg = SimpleNamespace(
        id=1,
        date="2026-06-16",
        text="Welcome",
        caption=None,
        from_user=SimpleNamespace(id=999, is_bot=True, username="StoryFetchBot", first_name="Bot"),
        reply_markup=markup,
    )

    data = serialize_pyrogram_message(msg)

    assert data["inline_keyboard_row_count"] == 3
    assert len(data["inline_keyboard"]) == 3
    assert len(data["inline_keyboard"][0]) == 1
    assert data["inline_keyboard"][0][0]["callback_data"] == "start:login"
    assert len(data["inline_keyboard"][1]) == 2
    assert [b["text"] for b in data["inline_keyboard"][1]] == ["Help", "Language"]
    assert len(data["inline_keyboard"][2]) == 1
    assert data["inline_keyboard"][2][0]["url"] == "https://t.me/storyfetch"


def test_serialize_pyrogram_message_entities_and_text_html() -> None:
    class TextWithHtml(str):
        @property
        def html(self) -> str:
            return "<tg-emoji emoji-id='111'>📥</tg-emoji> Send:"

    entities = [
        SimpleNamespace(
            type=SimpleNamespace(name="CUSTOM_EMOJI"),
            offset=0,
            length=2,
            custom_emoji_id="111",
            url=None,
            user=None,
            language=None,
            expandable=None,
            unix_time=None,
            date_time_format=None,
        ),
        SimpleNamespace(
            type=SimpleNamespace(name="BOLD"),
            offset=10,
            length=5,
            custom_emoji_id=None,
            url=None,
            user=None,
            language=None,
            expandable=None,
            unix_time=None,
            date_time_format=None,
        ),
        SimpleNamespace(
            type=SimpleNamespace(name="CUSTOM_EMOJI"),
            offset=20,
            length=2,
            custom_emoji_id="222",
            url=None,
            user=None,
            language=None,
            expandable=None,
            unix_time=None,
            date_time_format=None,
        ),
    ]
    msg = SimpleNamespace(
        id=7,
        date="2026-06-16",
        text=TextWithHtml("📥 Send:\n🔐 Login"),
        caption=None,
        entities=entities,
        from_user=SimpleNamespace(id=999, is_bot=True, username="StoryFetchBot", first_name="Bot"),
        reply_markup=None,
    )

    data = serialize_pyrogram_message(msg)

    assert data["text"] == "📥 Send:\n🔐 Login"
    assert data["text_html"] == "<tg-emoji emoji-id='111'>📥</tg-emoji> Send:"
    assert data["text_custom_emoji_count"] == 2
    assert len(data["entities"]) == 3
    assert data["entities"][0] == {
        "type": "custom_emoji",
        "offset": 0,
        "length": 2,
        "custom_emoji_id": "111",
    }
    assert data["entities"][1]["type"] == "bold"
    assert count_custom_emoji_entities(data["entities"]) == 2


def test_serialize_pyrogram_message_plain_text_no_entities() -> None:
    msg = SimpleNamespace(
        id=8,
        date="2026-06-16",
        text="Hello",
        caption=None,
        from_user=SimpleNamespace(id=999, is_bot=True, username="StoryFetchBot", first_name="Bot"),
        reply_markup=None,
    )

    data = serialize_pyrogram_message(msg)

    assert data["text"] == "Hello"
    assert "entities" not in data
    assert "text_html" not in data
    assert "text_custom_emoji_count" not in data


def test_load_and_filter_captured_updates_skips_outgoing(tmp_path: Path) -> None:
    path = tmp_path / "capture.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"update_id":1,"message":{"from_user":{"id":111},"text":"/start"}}',
                '{"_probe_capture":"outgoing","chat_id":111,"message":{"message_id":99,"chat":{"id":111}}}',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    loaded = load_captured_updates(path)
    outgoing = load_captured_outgoing_messages(path)

    assert len(loaded) == 1
    assert loaded[0]["update_id"] == 1
    assert len(outgoing) == 1
    assert outgoing[0]["_probe_capture"] == "outgoing"


def test_filter_outgoing_messages_for_chat() -> None:
    rows: list[dict[str, Any]] = [
        {"chat_id": 111, "message": {"chat": {"id": 111}}},
        {"chat_id": 222, "message": {"chat": {"id": 222}}},
        {"message": {"chat": {"id": 111}}},
    ]
    matched = filter_outgoing_messages_for_chat(rows, 111)
    assert len(matched) == 2


def test_load_and_filter_captured_updates(tmp_path: Path) -> None:
    path = tmp_path / "capture.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"update_id":1,"message":{"from_user":{"id":111},"text":"/start"}}',
                '{"update_id":2,"message":{"from_user":{"id":222},"text":"other"}}',
                '{"update_id":3,"callback_query":{"from":{"id":111},"data":"lang:uz"}}',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    loaded = load_captured_updates(path)
    filtered = filter_updates_for_user(loaded, 111)

    assert len(loaded) == 3
    assert len(filtered) == 2
    assert filtered[0]["update_id"] == 1
    assert filtered[1]["update_id"] == 3
