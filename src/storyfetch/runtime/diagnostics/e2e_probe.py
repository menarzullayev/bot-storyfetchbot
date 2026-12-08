"""E2E probe helpers — user-side message serialization."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Probe JSON: ikki manba — maqsadlari boshqacha (outgoing capture kerak emas).
PROBE_CAPTURE_SCOPE: dict[str, str] = {
    "bot_side_updates": "Incoming aiogram Updates (user → bot).",
    "bot_side_outgoing": (
        "Outgoing SendMessage/EditMessageText natijalari (bot → user), "
        "E2eOutgoingCaptureMiddleware orqali."
    ),
    "client_view": (
        "Pyrogram userbot chat history — foydalanuvchi ko'rgan javob, keyboard, entities."
    ),
}


def _serialize_entity_type(entity_type: Any) -> str:
    if entity_type is None:
        return ""
    value = getattr(entity_type, "value", None)
    if isinstance(value, str):
        return value
    if hasattr(entity_type, "name"):
        return str(entity_type.name).lower()
    return str(entity_type)


def _serialize_message_entity(entity: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "type": _serialize_entity_type(getattr(entity, "type", None)),
        "offset": getattr(entity, "offset", None),
        "length": getattr(entity, "length", None),
    }
    for field in (
        "url",
        "language",
        "custom_emoji_id",
        "expandable",
        "unix_time",
        "date_time_format",
    ):
        val = getattr(entity, field, None)
        if val is not None:
            row[field] = str(val) if field == "custom_emoji_id" else val
    user = getattr(entity, "user", None)
    if user is not None:
        row["user"] = {"id": getattr(user, "id", None)}
    return row


def _message_text_plain(text: Any) -> str | None:
    if text is None:
        return None
    return str(text)


def _message_entities(msg: Any) -> list[Any]:
    entities = getattr(msg, "entities", None)
    if entities:
        return list(entities)
    raw_text = getattr(msg, "text", None)
    text_entities = getattr(raw_text, "entities", None)
    if text_entities:
        return list(text_entities)
    return []


def _message_text_html(msg: Any, entities: list[Any]) -> str | None:
    raw_text = getattr(msg, "text", None)
    if raw_text is None:
        return None
    html = getattr(raw_text, "html", None)
    if html is not None:
        return str(html)
    if entities:
        try:
            from pyrogram.parser import Parser

            return Parser.unparse(str(raw_text), entities, True)
        except Exception:
            return None
    return None


def count_custom_emoji_entities(entities: list[dict[str, Any]] | None) -> int:
    """Probe JSON entities ichidagi custom emoji soni."""
    if not entities:
        return 0
    count = 0
    for entity in entities:
        if entity.get("custom_emoji_id"):
            count += 1
            continue
        if (
            entity.get("type") == "custom_emoji"
            or "custom_emoji" in str(entity.get("type", "")).lower()
        ):
            count += 1
    return count


def _serialize_inline_button(button: Any) -> dict[str, Any]:
    btn: dict[str, Any] = {"text": button.text}
    if getattr(button, "callback_data", None):
        btn["callback_data"] = button.callback_data
    if getattr(button, "url", None):
        btn["url"] = button.url
    if getattr(button, "icon_custom_emoji_id", None):
        btn["icon_custom_emoji_id"] = button.icon_custom_emoji_id
    if getattr(button, "style", None):
        style = button.style
        btn["style"] = style.value if hasattr(style, "value") else str(style)
    return btn


def serialize_pyrogram_message(msg: Any) -> dict[str, Any]:
    """Kurigram/Pyrogram Message → JSON-safe dict (client view)."""
    entities_raw = _message_entities(msg)
    entities = [_serialize_message_entity(entity) for entity in entities_raw]
    text_plain = _message_text_plain(getattr(msg, "text", None))
    text_html = _message_text_html(msg, entities_raw)
    data: dict[str, Any] = {
        "id": msg.id,
        "date": str(msg.date),
        "text": text_plain,
        "caption": msg.caption,
        "from_user": {
            "id": msg.from_user.id if msg.from_user else None,
            "is_bot": msg.from_user.is_bot if msg.from_user else None,
            "username": getattr(msg.from_user, "username", None) if msg.from_user else None,
            "first_name": getattr(msg.from_user, "first_name", None) if msg.from_user else None,
        },
    }
    if text_html is not None:
        data["text_html"] = text_html
    if entities:
        data["entities"] = entities
        data["text_custom_emoji_count"] = count_custom_emoji_entities(entities)
    markup = getattr(msg, "reply_markup", None)
    if markup and getattr(markup, "inline_keyboard", None):
        rows = [
            [_serialize_inline_button(button) for button in row] for row in markup.inline_keyboard
        ]
        data["inline_keyboard"] = rows
        data["inline_keyboard_row_count"] = len(rows)
    return data


async def collect_bot_messages(
    client: Any, bot_username: str, *, limit: int = 8
) -> list[dict[str, Any]]:
    """Oxirgi bot xabarlarini client tomondan yig'ish."""
    rows: list[dict[str, Any]] = []
    async for message in client.get_chat_history(bot_username, limit=limit):
        if message.from_user and message.from_user.is_bot:
            rows.append(serialize_pyrogram_message(message))
    return rows


async def collect_bot_messages_after(
    client: Any,
    bot_username: str,
    *,
    after_id: int,
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Faqat after_id dan keyin kelgan bot xabarlari (probe aralashmasin)."""
    rows: list[dict[str, Any]] = []
    async for message in client.get_chat_history(bot_username, limit=limit):
        if message.id <= after_id:
            continue
        if message.from_user and message.from_user.is_bot:
            rows.append(serialize_pyrogram_message(message))
    return rows


async def find_latest_bot_message_with_keyboard_after(
    client: Any,
    bot_username: str,
    *,
    after_id: int,
    limit: int = 12,
) -> Any | None:
    """after_id dan keyingi eng yangi inline-keyboard li bot xabari."""
    async for message in client.get_chat_history(bot_username, limit=limit):
        if message.id <= after_id:
            continue
        if not message.from_user or not message.from_user.is_bot:
            continue
        markup = getattr(message, "reply_markup", None)
        if markup and getattr(markup, "inline_keyboard", None):
            return message
    return None


async def get_bot_message_by_id(
    client: Any,
    bot_username: str,
    message_id: int,
    *,
    limit: int = 20,
) -> Any | None:
    async for message in client.get_chat_history(bot_username, limit=limit):
        if message.from_user and message.from_user.is_bot and message.id == message_id:
            return message
    return None


async def invoke_inline_callback(
    client: Any,
    bot_username: str,
    *,
    message_id: int,
    callback_data: str,
) -> dict[str, Any]:
    """Pyrogram orqali inline callback bosish."""
    # shortcut: kurigram stub does not re-export GetBotCallbackAnswer, remove when it does
    from pyrogram.raw.functions.messages import GetBotCallbackAnswer  # type: ignore[attr-defined]

    peer = await client.resolve_peer(bot_username)
    try:
        answer = await client.invoke(
            GetBotCallbackAnswer(
                peer=peer,
                msg_id=message_id,
                data=callback_data.encode(),
            )
        )
        return {
            "ok": True,
            "callback_data": callback_data,
            "message_id": message_id,
            "answer": {
                "message": getattr(answer, "message", None),
                "alert": getattr(answer, "alert", None),
                "url": getattr(answer, "url", None),
            },
        }
    except Exception as exc:
        return {
            "ok": False,
            "callback_data": callback_data,
            "message_id": message_id,
            "error": str(exc),
        }


def keyboard_has_callback(message: dict[str, Any], callback_data: str) -> bool:
    """Serialized message inline_keyboard ichida callback bormi."""
    for row in message.get("inline_keyboard") or []:
        if not isinstance(row, list):
            continue
        for btn in row:
            if isinstance(btn, dict) and btn.get("callback_data") == callback_data:
                return True
    return False


def load_captured_updates(path: Path) -> list[dict[str, Any]]:
    """Bot-side JSONL — faqat kiruvchi aiogram Update lar."""
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        row = json.loads(stripped)
        if row.get("_probe_capture") == "outgoing":
            continue
        rows.append(row)
    return rows


def load_captured_outgoing_messages(path: Path) -> list[dict[str, Any]]:
    """Bot-side JSONL — outgoing SendMessage/EditMessageText natijalari."""
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        row = json.loads(stripped)
        if row.get("_probe_capture") != "outgoing":
            continue
        rows.append(row)
    return rows


def filter_outgoing_messages_for_chat(
    messages: list[dict[str, Any]],
    chat_id: int,
) -> list[dict[str, Any]]:
    """Faqat berilgan private chat ga yuborilgan outgoing xabarlar."""
    matched: list[dict[str, Any]] = []
    for envelope in messages:
        if envelope.get("chat_id") == chat_id:
            matched.append(envelope)
            continue
        message = envelope.get("message")
        if isinstance(message, dict) and message.get("chat", {}).get("id") == chat_id:
            matched.append(envelope)
    return matched


def filter_updates_for_user(
    updates: list[dict[str, Any]], telegram_id: int
) -> list[dict[str, Any]]:
    """Faqat berilgan user bilan bog'liq Update lar."""
    matched: list[dict[str, Any]] = []
    for update in updates:
        user_id = _extract_user_id(update)
        if user_id == telegram_id:
            matched.append(update)
    return matched


def _extract_user_id(update: dict[str, Any]) -> int | None:
    for key in ("message", "edited_message", "callback_query"):
        block = update.get(key)
        if not isinstance(block, dict):
            continue
        user = block.get("from_user") or block.get("from")
        if isinstance(user, dict) and user.get("id") is not None:
            return int(user["id"])
    return None
