#!/usr/bin/env python3
"""RestrictedEmoji katalogini Bot API orqali yangilash."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aiogram import Bot

from storyfetch.bot.emojis.catalog import clear_catalog_cache
from storyfetch.config.loader import load_settings

SEED_DIR = ROOT / "src/storyfetch/bot/emojis/seed"
CATALOG_PATH = SEED_DIR / "RestrictedEmoji.json"
MANIFEST_PATH = SEED_DIR / "manifest.json"
PACK = "RestrictedEmoji"


async def export_catalog(bot: Bot, pack: str) -> dict:
    sticker_set = await bot.get_sticker_set(pack)
    rows = []
    seen: dict[str, str] = {}
    dupes: dict[str, list[str]] = {}
    for index, sticker in enumerate(sticker_set.stickers, 1):
        alt = sticker.emoji
        cid = str(sticker.custom_emoji_id) if sticker.custom_emoji_id else None
        if not cid:
            continue
        rows.append(
            {
                "index": index,
                "alt": alt,
                "icon_custom_emoji_id": cid,
                "animated": bool(sticker.is_animated),
                "is_video": bool(getattr(sticker, "is_video", False)),
            }
        )
        if alt in seen and seen[alt] != cid:
            dupes.setdefault(alt, [seen[alt]]).append(cid)
        else:
            seen.setdefault(alt, cid)

    return {
        "pack_key": pack,
        "short_name": sticker_set.name,
        "title": sticker_set.title,
        "url": f"https://t.me/addemoji/{pack}",
        "label": sticker_set.title,
        "sticker_type": getattr(sticker_set, "sticker_type", None),
        "exported_at": datetime.now(UTC).isoformat(),
        "count": len(rows),
        "unique_alts": len(seen),
        "duplicate_alts": dupes,
        "emojis": rows,
    }


def refresh_manifest(catalog: dict) -> None:
    manifest = {
        "version": 1,
        "description": "StoryFetch animated custom emoji — RestrictedEmoji katalog + UI mapping + admin overrides",
        "default_pack": PACK,
        "packs": {
            PACK: {
                "file": "RestrictedEmoji.json",
                "short_name": catalog["short_name"],
                "title": catalog["title"],
                "url": catalog["url"],
                "count": catalog["count"],
                "unique_alts": catalog["unique_alts"],
            }
        },
        "ui_file": "ui_emojis.json",
        "overrides_file": "overrides.json",
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


async def main() -> None:
    settings = load_settings()
    bot = Bot(token=settings.bot.token)
    try:
        catalog = await export_catalog(bot, PACK)
    finally:
        await bot.session.close()

    CATALOG_PATH.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    refresh_manifest(catalog)
    clear_catalog_cache()
    print(f"Wrote {CATALOG_PATH.name}: {catalog['count']} stickers")


if __name__ == "__main__":
    asyncio.run(main())
