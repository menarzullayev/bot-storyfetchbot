"""Start and stop the long-running process's monitoring: health server, heartbeat, Sentry."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from aiohttp import web

from storyfetch.runtime.health import READINESS, start_health_server
from storyfetch.shared.db.lifecycle import check_connection
from storyfetch.shared.logging import EventNames, get_logger
from storyfetch.shared.monitoring.heartbeat import Pulse, run_heartbeat
from storyfetch.shared.monitoring.sentry import init_sentry
from storyfetch.shared.monitoring.settings import MonitoringSettings

logger = get_logger("storyfetch.monitoring")

DB_TIMEOUT_S = 2.0
PULSE_TIMEOUT_S = 10.0
DbCheck = Callable[[], Awaitable[object]]


async def refresh_db(check: DbCheck = check_connection) -> None:
    """SELECT 1 on every minute tick: a database that fails later gives /ready 503 and /fail."""
    try:
        async with asyncio.timeout(DB_TIMEOUT_S):
            await check()
    except Exception as exc:  # includes the timeout
        READINESS.set_db(False)
        logger.warning(event=EventNames.DB_HEALTH_CHECK_FAILED, error_type=type(exc).__name__)
    else:
        READINESS.set_db(True)


def minute_checks(check: DbCheck, pulse: Pulse | None) -> Pulse:
    """One minute tick: the database check, then the Telegram pulse (getMe, with a timeout)."""

    async def run() -> None:
        await refresh_db(check)
        if pulse is not None:
            async with asyncio.timeout(PULSE_TIMEOUT_S):
                await pulse()
            READINESS.record_telegram_ok()

    return run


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

    heartbeat = asyncio.create_task(
        run_heartbeat(
            key,
            settings.hc_slug,
            READINESS.is_ready,
            pulse=minute_checks(check_connection, pulse),
        )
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
