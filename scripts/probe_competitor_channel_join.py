#!/usr/bin/env python3
"""Kanalga obuna bo'lib, raqobatchi botlarga /start qayta yuborish."""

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
WAIT_SECONDS = 8
GAP_SECONDS = 2


def _safe_filename(username: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", username.lstrip("@"))


def _channel_slug(value: str) -> str:
    value = value.strip().rstrip("/")
    if value.startswith("https://t.me/"):
        value = value.removeprefix("https://t.me/")
    return value.lstrip("@")


async def join_channels(client: Client, channels: list[str]) -> list[dict[str, Any]]:
    joined: list[dict[str, Any]] = []
    for raw in channels:
        slug = _channel_slug(raw)
        try:
            chat = await client.join_chat(slug)
            joined.append(
                {
                    "input": raw,
                    "username": getattr(chat, "username", None),
                    "title": getattr(chat, "title", None),
                    "id": chat.id,
                    "ok": True,
                    "error": None,
                }
            )
            print(f"[join ok] @{slug} — {getattr(chat, 'title', slug)}")
        except Exception as exc:  # noqa: BLE001
            joined.append(
                {
                    "input": raw,
                    "username": slug,
                    "title": None,
                    "id": None,
                    "ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            print(f"[join fail] @{slug} — {exc}")
        await asyncio.sleep(1)
    return joined


async def probe_bot_start(
    client: Client,
    *,
    bot_username: str,
    wait_seconds: int,
) -> dict[str, Any]:
    username = bot_username.lstrip("@")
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


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--join",
        action="append",
        default=[],
        metavar="CHANNEL",
        help="Kanal username yoki https://t.me/... havola",
    )
    parser.add_argument("bots", nargs="+", help="Qayta /start yuboriladigan botlar")
    parser.add_argument("--wait", type=int, default=WAIT_SECONDS)
    parser.add_argument("--persona", choices=("test", "root"), default="test")
    parser.add_argument(
        "--suffix",
        default="after-join",
        help="JSON fayl nomiga qo'shimcha (bo'sh = asosiy faylni overwrite)",
    )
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
        "probe_competitor_channel_join",
        api_id=settings.telegram.api_id,
        api_hash=settings.telegram.api_hash,
        session_string=session_string.strip(),
        in_memory=True,
    )
    await client.start()
    try:
        me = await client.get_me()
        joined = await join_channels(client, args.join) if args.join else []

        for index, bot in enumerate(args.bots):
            if index:
                await asyncio.sleep(GAP_SECONDS)
            result = await probe_bot_start(client, bot_username=bot, wait_seconds=args.wait)
            payload = {
                "generated_at": datetime.now(UTC).isoformat(),
                "phase": "after_channel_join" if joined else "start_only",
                "command": "/start",
                "wait_seconds": args.wait,
                "joined_channels": joined,
                "probed_by": {
                    "telegram_id": me.id,
                    "username": me.username,
                    "persona": args.persona,
                },
                "result": result,
            }
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            base = _safe_filename(bot)
            suffix = args.suffix.strip()
            name = f"{base}-{suffix}.json" if suffix else f"{base}.json"
            out_path = OUTPUT_DIR / name
            out_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            if suffix:
                latest = OUTPUT_DIR / f"{base}.json"
                latest.write_text(
                    json.dumps(payload, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
            text = (result.get("start_response") or {}).get("text") or ""
            caption = (result.get("start_response") or {}).get("caption") or ""
            preview = (text or caption).replace("\n", " ")[:120]
            print(f"[probe] @{result['bot_username']} → {out_path}")
            print(f"        {preview!r}")
    finally:
        await client.stop()


if __name__ == "__main__":
    asyncio.run(main())
