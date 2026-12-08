"""DB-driven emoji catalog overrides tests."""

from __future__ import annotations

import pytest
import sqlalchemy as sa

from storyfetch.modules.emoji.infrastructure.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
    EmojiUiKeyAltModel,
)
from storyfetch.presentation.bot.emojis.catalog import emoji_icon_id, ui_icon_id
from storyfetch.presentation.bot.emojis.db_catalog import refresh_emoji_db_cache
from storyfetch.shared.db.lifecycle import get_session_factory, startup_database


@pytest.mark.asyncio
async def test_db_default_index_and_fallback_low_to_high(alembic_db: str) -> None:
    await startup_database(alembic_db)
    factory = get_session_factory()

    async with factory() as session:
        # ui_key override: billing -> 💳
        session.add(EmojiUiKeyAltModel(ui_key="billing", alt="💳"))
        # alt ids: idx0 and idx1 exist
        session.add(EmojiAltIdModel(alt="💳", idx=0, icon_custom_emoji_id="111"))
        session.add(EmojiAltIdModel(alt="💳", idx=1, icon_custom_emoji_id="222"))
        session.add(EmojiAltDefaultIndexModel(alt="💳", default_index=1))

        await session.commit()
        await refresh_emoji_db_cache(session)

        assert emoji_icon_id("💳") == "222"
        assert ui_icon_id("billing") == "222"

        # Now: missing idx1 but defaultIndex=1 => fallback to idx0 (low->high).
        await session.execute(
            sa.delete(EmojiAltIdModel).where(
                (EmojiAltIdModel.alt == "💳") & (EmojiAltIdModel.idx == 1)
            )
        )
        # Keep default_index as 1
        await session.commit()
        await refresh_emoji_db_cache(session)

        assert emoji_icon_id("💳") == "111"
