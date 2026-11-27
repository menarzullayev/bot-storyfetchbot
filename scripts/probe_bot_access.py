#!/usr/bin/env python3
"""Bot API access audit — getMe va bog'liq metodlardan RAW JSON eksport."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aiogram import Bot
from aiogram.types import BotCommandScopeDefault

from storyfetch.config.loader import load_settings

OUTPUT_DIR = ROOT / "data" / "diagnostics"
OUTPUT_LATEST = OUTPUT_DIR / "bot-access-audit.json"
LOCALES = ("uz", "ru", "en")


def _jsonable(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


async def _safe(name: str, coro: Any) -> dict[str, Any]:
    try:
        result = await coro
        return {"ok": True, "result": _jsonable(result)}
    except Exception as exc:  # noqa: BLE001 — audit script collects all API outcomes
        return {"ok": False, "error": type(exc).__name__, "message": str(exc)}


def _capabilities_from_get_me(get_me: dict[str, Any] | None) -> dict[str, Any]:
    if not get_me:
        return {}
    keys = (
        "can_join_groups",
        "can_read_all_group_messages",
        "supports_inline_queries",
        "supports_guest_queries",
        "supports_join_request_queries",
        "can_connect_to_business",
        "has_main_web_app",
        "has_topics_enabled",
        "allows_users_to_create_topics",
        "can_manage_bots",
        "added_to_attachment_menu",
    )
    return {key: get_me.get(key) for key in keys if key in get_me}


async def collect_bot_access(bot: Bot) -> dict[str, Any]:
    fetched_at = datetime.now(UTC).isoformat()
    scope = BotCommandScopeDefault()

    get_me = await _safe("getMe", bot.get_me())
    me_result = get_me.get("result") if get_me.get("ok") else None

    commands_by_locale: dict[str, Any] = {}
    for locale in LOCALES:
        commands_by_locale[locale] = await _safe(
            f"getMyCommands:{locale}",
            bot.get_my_commands(scope=scope, language_code=locale),
        )
    commands_by_locale["default"] = await _safe(
        "getMyCommands:default",
        bot.get_my_commands(scope=scope),
    )

    names_by_locale = {
        locale: await _safe(
            f"getMyName:{locale}",
            bot.get_my_name(language_code=locale),
        )
        for locale in LOCALES
    }
    descriptions_by_locale = {
        locale: await _safe(
            f"getMyDescription:{locale}",
            bot.get_my_description(language_code=locale),
        )
        for locale in LOCALES
    }
    short_descriptions_by_locale = {
        locale: await _safe(
            f"getMyShortDescription:{locale}",
            bot.get_my_short_description(language_code=locale),
        )
        for locale in LOCALES
    }

    managed_bot_access: dict[str, Any] | None = None
    if me_result and me_result.get("id") is not None:
        managed_bot_access = await _safe(
            "getManagedBotAccessSettings",
            bot.get_managed_bot_access_settings(user_id=int(me_result["id"])),
        )

    payload: dict[str, Any] = {
        "meta": {
            "fetched_at": fetched_at,
            "source": "scripts/probe_bot_access.py",
            "bot_api_methods": [
                "getMe",
                "getWebhookInfo",
                "getMyStarBalance",
                "getMyDefaultAdministratorRights",
                "getMyCommands",
                "getMyName",
                "getMyDescription",
                "getMyShortDescription",
                "getManagedBotAccessSettings",
            ],
        },
        "summary": {
            "bot_id": me_result.get("id") if me_result else None,
            "username": me_result.get("username") if me_result else None,
            "is_bot": me_result.get("is_bot") if me_result else None,
            "capabilities": _capabilities_from_get_me(me_result),
        },
        "api": {
            "getMe": get_me,
            "getWebhookInfo": await _safe("getWebhookInfo", bot.get_webhook_info()),
            "getMyStarBalance": await _safe("getMyStarBalance", bot.get_my_star_balance()),
            "getMyDefaultAdministratorRights": await _safe(
                "getMyDefaultAdministratorRights",
                bot.get_my_default_administrator_rights(),
            ),
            "getMyCommands": commands_by_locale,
            "getMyName": names_by_locale,
            "getMyDescription": descriptions_by_locale,
            "getMyShortDescription": short_descriptions_by_locale,
            "getManagedBotAccessSettings": managed_bot_access,
        },
    }
    return payload


def write_report(payload: dict[str, Any]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    stamped = OUTPUT_DIR / f"bot-access-audit-{stamp}.json"
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    stamped.write_text(text, encoding="utf-8")
    OUTPUT_LATEST.write_text(text, encoding="utf-8")
    return stamped


async def main() -> None:
    settings = load_settings()
    if not settings.bot.token:
        print("MASTER_BOT_TOKEN yo'q — .env ni tekshiring", file=sys.stderr)
        sys.exit(1)

    bot = Bot(token=settings.bot.token)
    try:
        payload = await collect_bot_access(bot)
    finally:
        await bot.session.close()

    path = write_report(payload)
    caps = payload["summary"]["capabilities"]
    print(f"Wrote {path}")
    print(f"Latest: {OUTPUT_LATEST}")
    print(f"Bot: @{payload['summary'].get('username')} capabilities: {json.dumps(caps, ensure_ascii=False)}")


if __name__ == "__main__":
    asyncio.run(main())
