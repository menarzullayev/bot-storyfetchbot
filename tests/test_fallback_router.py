"""Fallback router — stale/unknown callback_data must still answer (no stuck spinner)."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from storyfetch.presentation.bot.handlers.fallback import create_fallback_router


@pytest.mark.asyncio
async def test_unmatched_callback_is_answered_with_stale_toast() -> None:
    router = create_fallback_router()
    handler = router.callback_query.handlers[0].callback

    callback = AsyncMock()
    callback.data = "start:language"  # pre-migration callback, no longer routed anywhere
    callback.from_user.id = 2013802500
    callback.answer = AsyncMock()

    def t(key: str, **_: object) -> str:
        return {"callback-stale-toast": "stale"}[key]

    await handler(callback, t=t)

    callback.answer.assert_awaited_once_with("stale", show_alert=False)


@pytest.mark.asyncio
async def test_fallback_router_has_no_filter_so_it_matches_any_callback() -> None:
    router = create_fallback_router()
    assert len(router.callback_query.handlers) == 1
    assert router.callback_query.handlers[0].filters == []
