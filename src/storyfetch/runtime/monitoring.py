"""Start and stop the long-running process's monitoring: health server, heartbeat, Sentry."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from aiohttp import web

from storyfetch.runtime.health import READINESS, start_health_server
from storyfetch.shared.logging import EventNames, get_logger
from storyfetch.shared.monitoring.heartbeat import Pulse, run_heartbeat
from storyfetch.shared.monitoring.sentry import init_sentry
from storyfetch.shared.monitoring.settings import MonitoringSettings

logger = get_logger("storyfetch.monitoring")


@dataclass
class _Handles:
    runner: web.AppRunner
    heartbeat: asyncio.Task[None] | None


_handles: _Handles | None = None


async def start_monitoring(
    settings: MonitoringSettings,
    *,
    environment: str,
    release: str,
    pulse: Pulse | None = None,
) -> None:
    global _handles
    if init_sentry(
        settings.sentry_dsn.get_secret_value() if settings.sentry_dsn else None,
        environment=environment,
        release=release,
    ):
        logger.info(event=EventNames.SENTRY_ENABLED)
    runner = await start_health_server(READINESS, settings.health_port)
    logger.info(event=EventNames.HEALTH_SERVER_STARTED, port=settings.health_port)
    # The loop always runs (the key only decides whether pings are sent). Its pulse is a getMe
    # that also refreshes the Telegram timestamp, so a quiet polling bot stays ready.
    key = settings.hc_ping_key.get_secret_value() if settings.hc_ping_key is not None else ""

    async def refresh_telegram() -> None:
        if pulse is not None:
            await pulse()
            READINESS.record_telegram_ok()

    heartbeat = asyncio.create_task(
        run_heartbeat(key, settings.hc_slug, READINESS.is_ready, pulse=refresh_telegram)
    )
    _handles = _Handles(runner=runner, heartbeat=heartbeat)


async def stop_monitoring() -> None:
    global _handles
    if _handles is None:
        return
    if _handles.heartbeat is not None:
        _handles.heartbeat.cancel()
    await _handles.runner.cleanup()
    _handles = None
