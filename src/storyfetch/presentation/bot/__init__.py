"""Telegram Bot API layer (aiogram, STORY-20)."""

from storyfetch.runtime.bot.dispatcher import create_dispatcher, run_polling
from storyfetch.runtime.bot.factory import create_bot

__all__ = ["create_bot", "create_dispatcher", "run_polling"]
