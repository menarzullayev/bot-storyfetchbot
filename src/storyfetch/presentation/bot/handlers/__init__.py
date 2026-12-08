"""Bot command and callback handlers."""

from storyfetch.presentation.bot.handlers.emoji_admin import create_emoji_admin_router
from storyfetch.presentation.bot.handlers.fallback import create_fallback_router
from storyfetch.presentation.bot.handlers.gate import create_gate_admin_router
from storyfetch.presentation.bot.handlers.help import create_help_router
from storyfetch.presentation.bot.handlers.language import create_language_router
from storyfetch.presentation.bot.handlers.login import create_login_router
from storyfetch.presentation.bot.handlers.logout import create_logout_router
from storyfetch.presentation.bot.handlers.sessions import create_sessions_router
from storyfetch.presentation.bot.handlers.start import create_start_router
from storyfetch.presentation.bot.handlers.story import create_story_router
from storyfetch.presentation.bot.handlers.watch import create_watch_router

__all__ = [
    "create_emoji_admin_router",
    "create_fallback_router",
    "create_gate_admin_router",
    "create_help_router",
    "create_language_router",
    "create_login_router",
    "create_logout_router",
    "create_sessions_router",
    "create_start_router",
    "create_story_router",
    "create_watch_router",
]
