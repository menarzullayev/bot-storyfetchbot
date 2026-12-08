"""StoryFetch CLI entry point."""

from __future__ import annotations

import asyncio
import contextlib

from storyfetch.runtime.bootstrap import bootstrap, shutdown_application
from storyfetch.runtime.bot.dispatcher import run_polling
from storyfetch.runtime.monitoring import start_monitoring, stop_monitoring
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.monitoring.settings import MonitoringSettings


async def run() -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    await start_monitoring(
        MonitoringSettings(), environment=settings.app.env, release=settings.app.version
    )
    try:
        await run_polling(container)
    except asyncio.CancelledError:
        raise
    finally:
        await stop_monitoring()
        await shutdown_application()


def main() -> None:
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run())


if __name__ == "__main__":
    main()
