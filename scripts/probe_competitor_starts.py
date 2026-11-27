#!/usr/bin/env python3
"""Raqobatchi botlarga /start yuborib, javoblarni alohida JSON ga saqlash."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client  # noqa: E402

from storyfetch.config.loader import load_settings  # noqa: E402
from storyfetch.diagnostics.e2e_probe import (
    collect_bot_messages,
    serialize_pyrogram_message,
)

OUTPUT_DIR = ROOT / "data" / "diagnostics" / "competitor-starts"
DEFAULT_BOTS = (
    "TGStoryDl_Bot",
    "Story_DownloaderBot",
    "msaver_bot",
    "StoryGridBot",
    "tele_story_bot",
    "tgstories_dl_bot",
)
WAIT_SECONDS = 6
GAP_SECONDS = 2


def _safe_filename(username: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", username.lstrip("@"))


async def probe_bot_start(
    client: Client,
    *,
    bot_username: str,
    wait_seconds: int,
) -> dict[str, Any]:
    username = bot_username.lstrip("@")
    try:
        sent = await client.send_message(username, "/start")
        await asyncio.sleep(wait_seconds)
        messages = await collect_bot_messages(client, username, limit=12)
        start_response = messages[0] if messages else None
        return {
            "bot_username": username,
            "ok": start_response is not None,
            "error": None,
            "sent_message": serialize_pyrogram_message(sent),
            "start_response": start_response,
            "recent_bot_messages": messages,
        }
    except Exception as exc:  # noqa: BLE001 — diagnostics script
        return {
            "bot_username": username,
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "sent_message": None,
            "start_response": None,
            "recent_bot_messages": [],
        }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "bots",
        nargs="*",
        default=list(DEFAULT_BOTS),
        help="Bot username(lar)i, masalan @TGStoryDl_Bot",
    )
    parser.add_argument("--wait", type=int, default=WAIT_SECONDS)
    parser.add_argument("--persona", choices=("test", "root"), default="test")
    args = parser.parse_args()

    settings = load_settings()
    session_attr = (
        "test_userbot_session_string"
        if args.persona == "test"
        else "root_userbot_session_string"
    )
    session_string = getattr(settings.telegram, session_attr)
    if not session_string.strip():
        print(f"❌ {session_attr} .env'da yo'q", file=sys.stderr)
        raise SystemExit(1)

    client = Client(
        "probe_competitor_starts",
        api_id=settings.telegram.api_id,
        api_hash=settings.telegram.api_hash,
        session_string=session_string.strip(),
        in_memory=True,
    )
    await client.start()
    saved: list[Path] = []
    try:
        me = await client.get_me()
        for index, bot in enumerate(args.bots):
            if index:
                await asyncio.sleep(GAP_SECONDS)
            result = await probe_bot_start(
                client,
                bot_username=bot,
                wait_seconds=args.wait,
            )
            stamp = datetime.now(UTC).isoformat()
            payload = {
                "generated_at": stamp,
                "command": "/start",
                "wait_seconds": args.wait,
                "probed_by": {
                    "telegram_id": me.id,
                    "username": me.username,
                    "persona": args.persona,
                },
                "result": result,
            }
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            out_path = OUTPUT_DIR / f"{_safe_filename(bot)}.json"
            out_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            saved.append(out_path)
            status = "ok" if result["ok"] else "fail"
            print(f"[{status}] @{result['bot_username']} → {out_path}")
    finally:
        await client.stop()

    print(f"\n📁 {len(saved)} ta fayl: {OUTPUT_DIR}")


if __name__ == "__main__":
    asyncio.run(main())
