"""Bot dispatcher and router tests (STORY-20)."""

from __future__ import annotations

import pytest

from storyfetch.bot.dispatcher import create_dispatcher
from storyfetch.bot.routers.root import build_root_router
from storyfetch.config.loader import load_settings
from storyfetch.core.bootstrap import bootstrap, shutdown_application


def test_root_router_includes_command_routers() -> None:
    router = build_root_router()
    sub_names = {sub.name for sub in router.sub_routers}
    assert sub_names == {
        "gate_admin",
        "emoji_admin",
        "start",
        "help",
        "language",
        "login",
        "logout",
        "sessions",
        "watch",
        "story",
        "fallback",
    }
    # fallback must stay last so it only catches callbacks no other router handled.
    assert router.sub_routers[-1].name == "fallback"


@pytest.mark.asyncio
async def test_dispatcher_builds_with_container(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    dp = create_dispatcher(container)
    assert dp is not None
    await shutdown_application()
