#!/usr/bin/env python3
"""Import multiple custom emoji packs into SQLite emoji catalog tables.

Mapping:
  packs order => index0/index1/index2...

This script seeds:
  - emoji_alt_ids (alt, idx) -> icon_custom_emoji_id
  - emoji_alt_default_indexes (alt) -> default_index (first available low->high)

It does NOT seed ui_key->alt mappings; those come from `ui_emojis.json` (or later admin overrides).
"""

from __future__ import annotations

import argparse
import asyncio
from collections import defaultdict
from collections.abc import Sequence

from aiogram import Bot
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import async_sessionmaker

from storyfetch.config.loader import load_settings
from storyfetch.db.lifecycle import shutdown_database, startup_database, get_session_factory
from storyfetch.db.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
)


async def _fetch_pack_rows(bot: Bot, pack: str) -> list[dict[str, str]]:
    sticker_set = await bot.get_sticker_set(pack)
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for sticker in sticker_set.stickers:
        alt = str(sticker.emoji or "")
        cid = str(sticker.custom_emoji_id) if sticker.custom_emoji_id else None
        if not alt or not cid:
            continue
        key = (alt, cid)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"alt": alt, "icon_custom_emoji_id": cid})
    return rows


def _build_bulk_upsert_alt_ids_sqlite(
    rows: list[dict[str, str]],
    *,
    idx: int,
) -> list[dict[str, str | int]]:
    out: list[dict[str, str | int]] = []
    for r in rows:
        out.append({"alt": r["alt"], "idx": idx, "icon_custom_emoji_id": r["icon_custom_emoji_id"]})
    return out


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--packs",
        nargs="+",
        required=True,
        help="Telegram emoji pack short names (e.g. RestrictedEmoji IconsInTg tgiosicons)",
    )
    args = parser.parse_args()

    settings = load_settings()
    bot = Bot(token=settings.bot.token)

    await startup_database(settings.database.url)
    factory: async_sessionmaker = get_session_factory()

    try:
        all_pack_rows: list[list[dict[str, str]]] = []
        for pack in args.packs:
            rows = await _fetch_pack_rows(bot, pack)
            all_pack_rows.append(rows)
            print(f"Fetched pack={pack} rows={len(rows)}")

        # alt -> first idx that has icon (low->high)
        alt_first_idx: dict[str, int] = {}

        bulk_alt_ids: list[dict[str, str | int]] = []
        for idx, rows in enumerate(all_pack_rows):
            for r in rows:
                alt = r["alt"]
                if alt not in alt_first_idx:
                    alt_first_idx[alt] = idx
            bulk_alt_ids.extend(_build_bulk_upsert_alt_ids_sqlite(rows, idx=idx))

        # Bulk upsert for emoji_alt_ids (PK: alt, idx)
        async with factory() as session:
            # SQLite upsert: INSERT ... ON CONFLICT (alt, idx) DO UPDATE ...
            stmt_ids = sa.dialects.sqlite.insert(EmojiAltIdModel).values(bulk_alt_ids)
            stmt_ids = stmt_ids.on_conflict_do_update(
                index_elements=["alt", "idx"],
                set_={"icon_custom_emoji_id": stmt_ids.excluded.icon_custom_emoji_id},
            )
            await session.execute(stmt_ids)

            default_rows: list[dict[str, str | int]] = [
                {"alt": alt, "default_index": idx} for alt, idx in alt_first_idx.items()
            ]
            if default_rows:
                stmt_def = sa.dialects.sqlite.insert(EmojiAltDefaultIndexModel).values(default_rows)
                stmt_def = stmt_def.on_conflict_do_update(
                    index_elements=["alt"],
                    set_={"default_index": stmt_def.excluded.default_index},
                )
                await session.execute(stmt_def)

            await session.commit()

        print(f"Seeded emoji_alt_ids={len(bulk_alt_ids)} rows")
        print(f"Seeded emoji_alt_default_indexes={len(alt_first_idx)} alts")
    finally:
        await bot.session.close()
        await shutdown_database()


if __name__ == "__main__":
    asyncio.run(main())

