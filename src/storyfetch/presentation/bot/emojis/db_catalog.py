"""SQLite runtime emoji catalog loader.

Loads admin overrides from DB into in-memory caches used by `catalog.py`.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.emoji.infrastructure.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
    EmojiUiKeyAltModel,
)
from storyfetch.presentation.bot.emojis import catalog as emoji_catalog


async def refresh_emoji_db_cache(session: AsyncSession) -> None:
    ui_key_to_alt: dict[str, str] = {}
    alt_default_index: dict[str, int] = {}
    alt_index_to_id: dict[str, dict[int, str]] = {}

    ui_rows = await session.execute(select(EmojiUiKeyAltModel.ui_key, EmojiUiKeyAltModel.alt))
    for ui_key, alt in ui_rows.all():
        ui_key_to_alt[str(ui_key)] = str(alt)

    default_rows = await session.execute(
        select(EmojiAltDefaultIndexModel.alt, EmojiAltDefaultIndexModel.default_index),
    )
    for alt, default_idx in default_rows.all():
        alt_default_index[str(alt)] = int(default_idx)

    id_rows = await session.execute(
        select(EmojiAltIdModel.alt, EmojiAltIdModel.idx, EmojiAltIdModel.icon_custom_emoji_id)
    )
    for alt, idx, icon_id in id_rows.all():
        alt_s = str(alt)
        idx_i = int(idx)
        alt_index_to_id.setdefault(alt_s, {})[idx_i] = str(icon_id)

    emoji_catalog.set_db_emoji_cache(
        alt_index_to_id=alt_index_to_id,
        alt_default_index=alt_default_index,
        ui_key_to_alt=ui_key_to_alt,
    )
