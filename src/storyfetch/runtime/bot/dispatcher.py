"""Aiogram dispatcher factory (STORY-20)."""

from __future__ import annotations

from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from storyfetch.presentation.bot.commands import register_bot_commands
from storyfetch.presentation.bot.middlewares.container import (
    InjectContainerMiddleware,
    LoggingMiddleware,
)
from storyfetch.presentation.bot.middlewares.e2e_capture import (
    E2eCaptureMiddleware,
    register_e2e_outgoing_capture,
)
from storyfetch.presentation.bot.middlewares.readiness import TelegramActivityMiddleware
from storyfetch.presentation.bot.routers.root import build_root_router
from storyfetch.runtime.bot.factory import create_bot
from storyfetch.runtime.container import Container
from storyfetch.runtime.health import READINESS
from storyfetch.shared.i18n.loader import I18n
from storyfetch.shared.logging import EventNames, get_logger
from storyfetch.shared.logging.context_aiogram import HandlerLogContext, UpdateLogContext


def create_dispatcher(container: Container) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(UpdateLogContext())
    dp.message.middleware(HandlerLogContext())
    dp.callback_query.middleware(HandlerLogContext())
    capture_path = container.settings.diagnostics.e2e_capture_path
    if capture_path is not None:
        dp.update.outer_middleware(E2eCaptureMiddleware(capture_path))
    dp.update.outer_middleware(TelegramActivityMiddleware(READINESS))
    dp.update.outer_middleware(InjectContainerMiddleware(container))
    dp.update.middleware(LoggingMiddleware())
    dp.include_router(build_root_router())
    return dp


async def run_polling(container: Container) -> None:
    """Start long-polling until cancelled."""
    logger = get_logger("storyfetch.bot")
    bot = create_bot(container.settings)
    capture_path = container.settings.diagnostics.e2e_capture_path
    if capture_path is not None:
        register_e2e_outgoing_capture(bot, capture_path)
    dp = create_dispatcher(container)
    await register_bot_commands(bot, container.i18n)
    logger.info(event=EventNames.BOT_STARTED)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info(event=EventNames.BOT_STOPPED)


def get_i18n_from_container(container: Container) -> I18n:
    return container.i18n
