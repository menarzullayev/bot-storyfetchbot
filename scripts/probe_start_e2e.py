#!/usr/bin/env python3
"""E2E: userbot /start + callback lar — client va bot tomondan RAW JSON.

Personalar:
  - test_user  — TEST_USERBOT_SESSION_STRING (prod bo'lmagan test akkaunt)
  - root_admin — ROOT_USERBOT_SESSION_STRING (ROOT_ADMINS_IDS dagi admin)

Oldin session stringlar kerak::

    uv run python scripts/login_userbot_env.py test
    uv run python scripts/login_userbot_env.py root

Botni capture bilan ishga tushiring::

    STORYFETCH_E2E_CAPTURE_PATH=data/diagnostics/probe-start-e2e-bot.jsonl \\
        uv run python -m storyfetch

Keyin::

    uv run python scripts/probe_start_e2e.py

Natija: ``data/diagnostics/probe-start-e2e.json``
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client  # noqa: E402
from pyrogram.raw.functions.messages import GetBotCallbackAnswer  # noqa: E402

from storyfetch.config.loader import load_settings  # noqa: E402
from storyfetch.diagnostics.e2e_probe import (  # noqa: E402
    PROBE_CAPTURE_SCOPE,
    collect_bot_messages,
    filter_outgoing_messages_for_chat,
    filter_updates_for_user,
    load_captured_outgoing_messages,
    load_captured_updates,
)

OUTPUT_DIR = ROOT / "data" / "diagnostics"
OUTPUT_LATEST = OUTPUT_DIR / "probe-start-e2e.json"
DEFAULT_CAPTURE = OUTPUT_DIR / "probe-start-e2e-bot.jsonl"
WAIT_SECONDS = 5


async def _invoke_callback(client: Client, bot_username: str, msg: Any, data: str) -> dict[str, Any]:
    peer = await client.resolve_peer(bot_username)
    try:
        answer = await client.invoke(
            GetBotCallbackAnswer(
                peer=peer,
                msg_id=msg.id,
                data=data.encode(),
            )
        )
        return {
            "ok": True,
            "callback_data": data,
            "message_id": msg.id,
            "answer": {
                "message": getattr(answer, "message", None),
                "alert": getattr(answer, "alert", None),
                "url": getattr(answer, "url", None),
            },
        }
    except Exception as exc:  # noqa: BLE001 — probe collects failures
        return {
            "ok": False,
            "callback_data": data,
            "message_id": msg.id,
            "error": type(exc).__name__,
            "message": str(exc),
        }


async def _latest_bot_message_with_keyboard(client: Client, bot_username: str) -> Any | None:
    async for message in client.get_chat_history(bot_username, limit=12):
        if (
            message.from_user
            and message.from_user.is_bot
            and message.reply_markup
            and getattr(message.reply_markup, "inline_keyboard", None)
        ):
            return message
    return None


async def run_persona_probe(
    *,
    client: Client,
    bot_username: str,
    persona: str,
    root_admin_ids: list[int],
) -> dict[str, Any]:
    me = await client.get_me()
    telegram_id = me.id
    is_root_admin = telegram_id in root_admin_ids
    steps: list[dict[str, Any]] = []

    await client.send_message(bot_username, "/start")
    await asyncio.sleep(WAIT_SECONDS)
    steps.append(
        {
            "phase": "after_/start",
            "client_messages": await collect_bot_messages(client, bot_username),
        }
    )

    start_msg = await _latest_bot_message_with_keyboard(client, bot_username)
    if start_msg is None:
        return {
            "persona": persona,
            "ok": False,
            "telegram_id": telegram_id,
            "username": me.username,
            "is_root_admin": is_root_admin,
            "error": "Start xabari (inline keyboard) topilmadi",
            "steps": steps,
        }

    lang_menu = await _invoke_callback(client, bot_username, start_msg, "start:language")
    steps.append({"phase": "callback_start:language", "invoke": lang_menu})
    await asyncio.sleep(WAIT_SECONDS)
    steps.append(
        {
            "phase": "after_start:language",
            "client_messages": await collect_bot_messages(client, bot_username),
        }
    )

    picker_msg = await _latest_bot_message_with_keyboard(client, bot_username)
    if picker_msg is not None and picker_msg.id != start_msg.id:
        lang_uz = await _invoke_callback(client, bot_username, picker_msg, "lang:uz")
        steps.append({"phase": "callback_lang:uz", "invoke": lang_uz})
        await asyncio.sleep(WAIT_SECONDS)
        steps.append(
            {
                "phase": "after_lang:uz",
                "client_messages": await collect_bot_messages(client, bot_username),
            }
        )

    return {
        "persona": persona,
        "ok": True,
        "telegram_id": telegram_id,
        "username": me.username,
        "is_root_admin": is_root_admin,
        "steps": steps,
    }


async def _run_persona(
    *,
    persona: str,
    session_string: str,
    api_id: int,
    api_hash: str,
    bot_username: str,
    root_admin_ids: list[int],
) -> dict[str, Any]:
    if not session_string.strip():
        return {
            "persona": persona,
            "ok": False,
            "skipped": True,
            "error": f"{persona} session string yo'q (.env)",
        }

    client = Client(
        f"probe_start_{persona}",
        api_id=api_id,
        api_hash=api_hash,
        session_string=session_string.strip(),
        in_memory=True,
    )
    await client.start()
    try:
        return await run_persona_probe(
            client=client,
            bot_username=bot_username,
            persona=persona,
            root_admin_ids=root_admin_ids,
        )
    finally:
        await client.stop()


def _stamp_path(latest: Path) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return latest.with_name(f"{latest.stem}-{stamp}{latest.suffix}")


async def main() -> None:
    settings = load_settings()
    capture_path = settings.diagnostics.e2e_capture_path or DEFAULT_CAPTURE
    bot_username = settings.bot.username.lstrip("@")

    if not settings.telegram.api_id or not settings.telegram.api_hash:
        print("MASTER_TELEGRAM_API_ID va MASTER_TELEGRAM_API_HASH kerak", file=sys.stderr)
        sys.exit(1)

    print(
        "E2E probe: bot capture yoqilgan bo'lishi kerak.\n"
        f"  STORYFETCH_E2E_CAPTURE_PATH={capture_path}\n"
        "  uv run python -m storyfetch\n",
        file=sys.stderr,
    )

    # Truncate capture file so this run only sees fresh bot-side updates
    capture_path.parent.mkdir(parents=True, exist_ok=True)
    capture_path.write_text("", encoding="utf-8")

    personas: list[tuple[str, str]] = [
        ("test_user", settings.telegram.test_userbot_session_string),
        ("root_admin", settings.telegram.root_userbot_session_string),
    ]

    report: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "bot": bot_username,
        "root_admin_ids": settings.admin.root_admin_ids,
        "capture_path": str(capture_path),
        "_capture_scope": PROBE_CAPTURE_SCOPE,
        "personas": [],
    }

    for persona_name, session_string in personas:
        result = await _run_persona(
            persona=persona_name,
            session_string=session_string,
            api_id=settings.telegram.api_id,
            api_hash=settings.telegram.api_hash,
            bot_username=bot_username,
            root_admin_ids=settings.admin.root_admin_ids,
        )
        if result.get("telegram_id") is not None:
            chat_id = int(result["telegram_id"])
            all_updates = load_captured_updates(capture_path)
            result["bot_side_updates"] = filter_updates_for_user(all_updates, chat_id)
            result["bot_side_outgoing"] = filter_outgoing_messages_for_chat(
                load_captured_outgoing_messages(capture_path),
                chat_id,
            )
        report["personas"].append(result)

    report["ok"] = any(p.get("ok") for p in report["personas"])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamped = _stamp_path(OUTPUT_LATEST)
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    OUTPUT_LATEST.write_text(payload, encoding="utf-8")
    stamped.write_text(payload, encoding="utf-8")

    print(payload)
    print(f"\n📄 {OUTPUT_LATEST}")
    print(f"📄 {stamped}")


if __name__ == "__main__":
    asyncio.run(main())
