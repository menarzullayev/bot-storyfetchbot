#!/usr/bin/env python3
"""Userbot login → session string ni `.env` ga yozish (E2E probe uchun).

tgplatform ``userbot-login`` ga o'xshash interaktiv Kurigram login, lekin natija
``TEST_USERBOT_SESSION_STRING`` yoki ``ROOT_USERBOT_SESSION_STRING`` ga yoziladi.

Misol::

    uv run python scripts/login_userbot_env.py test
    uv run python scripts/login_userbot_env.py root
    uv run python scripts/login_userbot_env.py root --qr

``root`` — ``ROOT_ADMINS_IDS`` dagi akkaunt bilan kirish tavsiya etiladi.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client  # noqa: E402

from storyfetch.config.env_file import upsert_env_var  # noqa: E402
from storyfetch.config.loader import load_settings, resolve_env_file_path  # noqa: E402

PERSONA_ENV_KEYS = {
    "test": "TEST_USERBOT_SESSION_STRING",
    "root": "ROOT_USERBOT_SESSION_STRING",
}


async def _login_interactive(*, api_id: int, api_hash: str, name: str) -> tuple[Any, str]:
    client = Client(name, api_id=api_id, api_hash=api_hash, in_memory=True)
    print("📲 Telegram login — telefon, kod va (kerak bo'lsa) 2FA so'raladi...")
    await client.start()
    me = await client.get_me()
    session_string = await client.export_session_string()
    await client.stop()
    return me, session_string


async def _login_qr(
    *,
    api_id: int,
    api_hash: str,
    name: str,
    password: str | None,
    except_ids: list[int],
) -> tuple[Any, str]:
    try:
        importlib.import_module("qrcode")
    except ImportError as exc:
        msg = "QR uchun `qrcode` paketi kerak: uv add qrcode"
        raise RuntimeError(msg) from exc

    client = Client(name, api_id=api_id, api_hash=api_hash, in_memory=True)
    if password:
        client.password = password

    print(
        "📷 QR login — telefoningizda:\n"
        "   Settings → Privacy and Security → Active Sessions → Scan QR Code\n",
    )
    await client.connect()
    try:
        me = await client.authorize_qr(except_ids=except_ids or [])
        session_string = await client.export_session_string()
    finally:
        await client.disconnect()
    return me, session_string


async def run_login(args: argparse.Namespace) -> int:
    settings = load_settings(env_file=args.env_file)
    env_path = resolve_env_file_path(args.env_file)
    env_key = PERSONA_ENV_KEYS[args.persona]

    if not settings.telegram.api_id or not settings.telegram.api_hash:
        print("❌ MASTER_TELEGRAM_API_ID va MASTER_TELEGRAM_API_HASH .env'da kerak.", file=sys.stderr)
        return 1

    client_name = f"storyfetch_login_{args.persona}"
    try:
        if args.qr:
            me, session_string = await _login_qr(
                api_id=settings.telegram.api_id,
                api_hash=settings.telegram.api_hash,
                name=client_name,
                password=args.password,
                except_ids=args.except_id or [],
            )
        else:
            me, session_string = await _login_interactive(
                api_id=settings.telegram.api_id,
                api_hash=settings.telegram.api_hash,
                name=client_name,
            )
    except Exception as exc:  # noqa: BLE001 — CLI reports login failure
        print(f"❌ Login xato: {exc}", file=sys.stderr)
        return 1

    replaced = upsert_env_var(env_path, env_key, session_string)
    action = "yangilandi" if replaced else "qo'shildi"

    print(f"✅ Kirildi: {me.first_name} (id={me.id}, @{me.username or '—'})")
    print(f"✅ {env_path}: {env_key} {action}")

    if args.persona == "root":
        root_ids = settings.admin.root_admin_ids
        if me.id not in root_ids:
            print(
                f"⚠️  id={me.id} ROOT_ADMINS_IDS ichida emas ({root_ids}). "
                "E2E root_admin probe kutilganidek ishlamasligi mumkin.",
                file=sys.stderr,
            )
        else:
            print(f"✅ ROOT admin tasdiqlandi (id={me.id})")

    if args.persona == "test" and me.id in settings.admin.root_admin_ids:
        print(
            "⚠️  Bu akkaunt ROOT admin — test user uchun alohida (prod bo'lmagan) akkaunt tavsiya etiladi.",
            file=sys.stderr,
        )

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Userbot login → .env session string")
    parser.add_argument(
        "persona",
        choices=sorted(PERSONA_ENV_KEYS),
        help="test → TEST_USERBOT_SESSION_STRING, root → ROOT_USERBOT_SESSION_STRING",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="`.env` yo'li (default: STORYFETCH_ENV_FILE yoki ./.env)",
    )
    parser.add_argument("--qr", action="store_true", help="QR kod bilan login (qrcode paketi kerak)")
    parser.add_argument("--password", default=None, help="2FA parol (QR yoki headless)")
    parser.add_argument(
        "--except-id",
        type=int,
        action="append",
        default=[],
        help="QR login: istisno session id (takrorlanishi mumkin)",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run_login(args)))


if __name__ == "__main__":
    main()
