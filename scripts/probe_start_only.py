#!/usr/bin/env python3
"""E2E: faqat /start — bitta persona, client + bot tomondan RAW JSON."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client  # noqa: E402

from storyfetch.config.loader import load_settings  # noqa: E402
from storyfetch.diagnostics.e2e_probe import (
    PROBE_CAPTURE_SCOPE,
    collect_bot_messages_after,
    filter_outgoing_messages_for_chat,
    filter_updates_for_user,
    load_captured_outgoing_messages,
    load_captured_updates,
    serialize_pyrogram_message,
)

OUTPUT_DIR = ROOT / "data" / "diagnostics"
DEFAULT_CAPTURE = OUTPUT_DIR / "probe-start-e2e-bot.jsonl"
WAIT_SECONDS = 6

PERSONA_SESSION = {
    "test": "test_userbot_session_string",
    "root": "root_userbot_session_string",
}


async def probe_start_only(
    *,
    session_string: str,
    api_id: int,
    api_hash: str,
    bot_username: str,
    persona: str,
    capture_path: Path,
    wait_seconds: int,
) -> dict[str, Any]:
    client = Client(
        f"probe_start_only_{persona}",
        api_id=api_id,
        api_hash=api_hash,
        session_string=session_string.strip(),
        in_memory=True,
    )
    await client.start()
    try:
        me = await client.get_me()
        sent = await client.send_message(bot_username, "/start")
        await asyncio.sleep(wait_seconds)

        client_messages = await collect_bot_messages_after(
            client,
            bot_username,
            after_id=sent.id,
        )
        bot_side = filter_updates_for_user(load_captured_updates(capture_path), me.id)
        bot_outgoing = filter_outgoing_messages_for_chat(
            load_captured_outgoing_messages(capture_path),
            me.id,
        )

        return {
            "persona": persona,
            "ok": bool(client_messages),
            "telegram_id": me.id,
            "username": me.username,
            "sent_message": serialize_pyrogram_message(sent),
            "client_view": {
                "bot_messages_after_start": client_messages,
            },
            "bot_side_updates": bot_side,
            "bot_side_outgoing": bot_outgoing,
        }
    finally:
        await client.stop()


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("persona", choices=("test", "root"))
    parser.add_argument("--wait", type=int, default=WAIT_SECONDS)
    args = parser.parse_args()

    settings = load_settings()
    capture_path = settings.diagnostics.e2e_capture_path or DEFAULT_CAPTURE
    session_attr = PERSONA_SESSION[args.persona]
    session_string = getattr(settings.telegram, session_attr)
    bot_username = settings.bot.username.lstrip("@")

    if not session_string.strip():
        print(f"❌ {session_attr} .env'da yo'q", file=sys.stderr)
        raise SystemExit(1)

    capture_path.parent.mkdir(parents=True, exist_ok=True)
    capture_path.write_text("", encoding="utf-8")

    result = await probe_start_only(
        session_string=session_string,
        api_id=settings.telegram.api_id,
        api_hash=settings.telegram.api_hash,
        bot_username=bot_username,
        persona=args.persona,
        capture_path=capture_path,
        wait_seconds=args.wait,
    )

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    latest = OUTPUT_DIR / f"probe-start-only-{args.persona}.json"
    stamped = OUTPUT_DIR / f"probe-start-only-{args.persona}-{stamp}.json"

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "bot": bot_username,
        "capture_path": str(capture_path),
        "command": "/start",
        "wait_seconds": args.wait,
        "_capture_scope": PROBE_CAPTURE_SCOPE,
        "result": result,
    }

    payload = json.dumps(report, indent=2, ensure_ascii=False)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    latest.write_text(payload, encoding="utf-8")
    stamped.write_text(payload, encoding="utf-8")

    print(payload)
    print(f"\n📄 {latest}")
    print(f"📄 {stamped}")


if __name__ == "__main__":
    asyncio.run(main())
