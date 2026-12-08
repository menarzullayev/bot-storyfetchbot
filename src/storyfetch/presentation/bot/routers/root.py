"""Root bot router — aggregates feature routers."""

from __future__ import annotations

from aiogram import Router

from storyfetch.presentation.bot.handlers import (
    create_emoji_admin_router,
    create_fallback_router,
    create_gate_admin_router,
    create_help_router,
    create_language_router,
    create_login_router,
    create_logout_router,
    create_sessions_router,
    create_start_router,
    create_story_router,
    create_watch_router,
)


def build_root_router() -> Router:
    root = Router(name="root")
    root.include_router(create_gate_admin_router())
    root.include_router(create_emoji_admin_router())
    root.include_router(create_start_router())
    root.include_router(create_help_router())
    root.include_router(create_language_router())
    root.include_router(create_login_router())
    root.include_router(create_logout_router())
    root.include_router(create_sessions_router())
    root.include_router(create_watch_router())
    root.include_router(create_story_router())
    # Must stay last: catches any callback_data no router above matched
    # (e.g. stale pre-migration keyboards) so answerCallbackQuery always fires.
    root.include_router(create_fallback_router())
    return root
