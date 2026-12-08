"""Bot factory — aiogram Bot construction without dispatcher/container deps."""

from __future__ import annotations

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from storyfetch.shared.config.models import Settings


def create_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot.token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True,
        ),
    )
