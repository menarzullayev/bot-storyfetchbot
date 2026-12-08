"""StoryFetch CLI entry point."""

from __future__ import annotations

import asyncio
import contextlib

from storyfetch.runtime.bootstrap import bootstrap, shutdown_application
from storyfetch.runtime.bot.dispatcher import run_polling
from storyfetch.shared.config.loader import load_settings


async def run() -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    try:
        await run_polling(container)
    except asyncio.CancelledError:
        raise
    finally:
        await shutdown_application()


def main() -> None:
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run())


if __name__ == "__main__":
    main()
