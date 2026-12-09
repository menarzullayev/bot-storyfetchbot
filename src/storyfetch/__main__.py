"""StoryFetch CLI entry point."""

from __future__ import annotations

import asyncio
import contextlib

from aiogram import Bot

from storyfetch.runtime.bootstrap import bootstrap, shutdown_application
from storyfetch.runtime.bot.dispatcher import run_polling
from storyfetch.runtime.monitoring import start_monitoring, stop_monitoring
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.config.models import Settings
from storyfetch.shared.monitoring.settings import MonitoringSettings


def create_pulse_bot(settings: Settings) -> Bot:
    # Imported here: the bot package's import order is fixed by the dispatcher, not this module.
    from storyfetch.runtime.bot.factory import create_bot

    return create_bot(settings)


async def run() -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    # A separate bot for the heartbeat's getMe; run_polling keeps its own instance.
    pulse_bot = create_pulse_bot(settings)

    async def pulse() -> None:
        await pulse_bot.get_me()

    await start_monitoring(
        MonitoringSettings(),
        environment=settings.app.env,
        release=settings.app.version,
        pulse=pulse,
    )
    try:
        await run_polling(container)
    except asyncio.CancelledError:
        raise
    finally:
        await stop_monitoring()
        await pulse_bot.session.close()
        await shutdown_application()


def main() -> None:
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run())


if __name__ == "__main__":
    main()
