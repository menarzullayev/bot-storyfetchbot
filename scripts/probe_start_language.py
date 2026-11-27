#!/usr/bin/env python3
"""E2E: /start → /start → Settings → Language — RAW JSON (Settings hub UX)."""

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
    find_latest_bot_message_with_keyboard_after,
    get_bot_message_by_id,
    invoke_inline_callback,
    keyboard_has_callback,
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


async def probe_start_settings_language(
    *,
    session_string: str,
    api_id: int,
    api_hash: str,
    bot_username: str,
    persona: str,
    capture_path: Path,
    wait_seconds: int,
    pick_locale: str | None,
) -> dict[str, Any]:
    client = Client(
        f"probe_start_settings_language_{persona}",
        api_id=api_id,
        api_hash=api_hash,
        session_string=session_string.strip(),
        in_memory=True,
    )
    await client.start()
    try:
        me = await client.get_me()
        sent_first = await client.send_message(bot_username, "/start")
        await asyncio.sleep(wait_seconds)
        after_first_messages = await collect_bot_messages_after(
            client,
            bot_username,
            after_id=sent_first.id,
            limit=4,
        )

        sent_second = await client.send_message(bot_username, "/start")
        await asyncio.sleep(wait_seconds)

        onboarding = await find_latest_bot_message_with_keyboard_after(
            client,
            bot_username,
            after_id=sent_second.id,
        )
        if onboarding is None:
            return {
                "persona": persona,
                "ok": False,
                "error": "Returning /start dan keyin onboarding xabari topilmadi",
                "telegram_id": me.id,
            }

        onboarding_id = onboarding.id
        steps: list[dict[str, Any]] = [
            {
                "phase": "after_first_start",
                "sent_message_id": sent_first.id,
                "bot_messages": after_first_messages,
            },
            {
                "phase": "after_second_start",
                "sent_message_id": sent_second.id,
                "onboarding_message": serialize_pyrogram_message(onboarding),
            },
        ]

        settings_click = await invoke_inline_callback(
            client,
            bot_username,
            message_id=onboarding_id,
            callback_data="start:settings",
        )
        await asyncio.sleep(wait_seconds)
        settings_msg = await get_bot_message_by_id(client, bot_username, onboarding_id)
        settings_serialized = (
            serialize_pyrogram_message(settings_msg) if settings_msg is not None else None
        )
        steps.append(
            {
                "phase": "callback_start:settings",
                "invoke": settings_click,
                "same_message_id": onboarding_id,
                "edited_message": settings_serialized,
                "has_settings_language_button": (
                    keyboard_has_callback(settings_serialized or {}, "settings:language")
                    if settings_serialized
                    else False
                ),
            }
        )

        language_click = await invoke_inline_callback(
            client,
            bot_username,
            message_id=onboarding_id,
            callback_data="settings:language",
        )
        await asyncio.sleep(wait_seconds)
        language_msg = await get_bot_message_by_id(client, bot_username, onboarding_id)
        language_serialized = (
            serialize_pyrogram_message(language_msg) if language_msg is not None else None
        )
        steps.append(
            {
                "phase": "callback_settings:language",
                "invoke": language_click,
                "same_message_id": onboarding_id,
                "edited_message": language_serialized,
                "has_lang_buttons": (
                    keyboard_has_callback(language_serialized or {}, "lang:uz")
                    if language_serialized
                    else False
                ),
            }
        )

        if pick_locale and language_msg is not None:
            locale_click = await invoke_inline_callback(
                client,
                bot_username,
                message_id=onboarding_id,
                callback_data=f"lang:{pick_locale}",
            )
            await asyncio.sleep(wait_seconds)
            welcome_msg = await get_bot_message_by_id(client, bot_username, onboarding_id)
            steps.append(
                {
                    "phase": f"callback_lang:{pick_locale}",
                    "invoke": locale_click,
                    "same_message_id": onboarding_id,
                    "edited_message": (
                        serialize_pyrogram_message(welcome_msg) if welcome_msg else None
                    ),
                }
            )

        bot_side = filter_updates_for_user(load_captured_updates(capture_path), me.id)
        bot_outgoing = filter_outgoing_messages_for_chat(
            load_captured_outgoing_messages(capture_path),
            me.id,
        )

        ok = (
            settings_click.get("ok", False)
            and language_click.get("ok", False)
            and bool(settings_serialized)
            and bool(language_serialized)
            and keyboard_has_callback(settings_serialized or {}, "settings:language")
            and keyboard_has_callback(language_serialized or {}, "lang:uz")
        )

        return {
            "persona": persona,
            "ok": ok,
            "telegram_id": me.id,
            "username": me.username,
            "sent_messages": {
                "first_start": serialize_pyrogram_message(sent_first),
                "second_start": serialize_pyrogram_message(sent_second),
            },
            "onboarding_message_id": onboarding_id,
            "steps": steps,
            "client_view": {
                "bot_messages_after_second_start": await collect_bot_messages_after(
                    client,
                    bot_username,
                    after_id=sent_second.id,
                    limit=6,
                ),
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
    parser.add_argument("--pick-locale", choices=("uz", "ru", "en"), default=None)
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="DB/log tozalash + migrate + bot ishga tushirish (bitta probe ichida first+second /start)",
    )
    args = parser.parse_args()

    if args.fresh:
        import subprocess

        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "dev_fresh_start_probe.py"), "--prepare-only"],
            cwd=ROOT,
            check=True,
        )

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

    result = await probe_start_settings_language(
        session_string=session_string,
        api_id=settings.telegram.api_id,
        api_hash=settings.telegram.api_hash,
        bot_username=bot_username,
        persona=args.persona,
        capture_path=capture_path,
        wait_seconds=args.wait,
        pick_locale=args.pick_locale,
    )

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    latest = OUTPUT_DIR / f"probe-start-language-{args.persona}.json"
    stamped = OUTPUT_DIR / f"probe-start-language-{args.persona}-{stamp}.json"

    flow = "/start → /start → start:settings → settings:language"
    if args.pick_locale:
        flow += f" → lang:{args.pick_locale}"

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "bot": bot_username,
        "capture_path": str(capture_path),
        "flow": flow,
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

    if not result.get("ok"):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
