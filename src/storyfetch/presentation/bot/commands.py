"""Bot menu commands — setMyCommands per locale."""

from __future__ import annotations

from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeDefault

from storyfetch.shared.i18n.loader import I18n

_COMMANDS = ("start", "help", "story", "watch", "watched", "login", "logout", "language")


async def register_bot_commands(bot: Bot, i18n: I18n) -> None:
    """Register localized slash commands in Telegram menu."""
    for locale in ("uz", "ru", "en"):
        commands = [
            BotCommand(command=name, description=i18n.t(f"command-{name}", locale=locale))
            for name in _COMMANDS
        ]
        await bot.set_my_commands(commands, scope=BotCommandScopeDefault(), language_code=locale)
