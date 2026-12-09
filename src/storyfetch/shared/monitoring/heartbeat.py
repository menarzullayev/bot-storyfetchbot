"""Healthchecks.io heartbeat: start, then a ping per interval (ok when ready, else /fail)."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Literal

import aiohttp

from storyfetch.shared.logging import EventNames, get_logger

HC_BASE = "https://hc-ping.com"
PingAction = Literal["", "start", "fail"]
Sender = Callable[[str], Awaitable[None]]
Pulse = Callable[[], Awaitable[None]]

logger = get_logger("storyfetch.heartbeat")


def ping_url(key: str, slug: str, action: PingAction = "") -> str:
    """Ping URL; `/start` or `/fail` before the query, `?create=1` on every URL (0008.11b)."""
    suffix = f"/{action}" if action else ""
    return f"{HC_BASE}/{key}/{slug}{suffix}?create=1"


async def send_ping(url: str) -> None:
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session, session.get(url) as resp:
        resp.raise_for_status()


async def _ping_safely(send: Sender, url: str) -> None:
    # Never log the URL: it carries the ping key.
    try:
        await send(url)
    except Exception as exc:
        logger.warning(event=EventNames.HEARTBEAT_PING_FAILED, error_type=type(exc).__name__)


async def run_heartbeat(
    key: str,
    slug: str,
    is_ready: Callable[[], bool],
    *,
    interval: float = 60.0,
    send: Sender = send_ping,
    pulse: Pulse | None = None,
) -> None:
    """The minute loop, always running: `start` once, then per interval a pulse (getMe, which
    refreshes the Telegram timestamp), the readiness check and one ping (ok when ready, `/fail`
    when not). Without a key the loop still runs, but nothing is sent."""
    if key:
        await _ping_safely(send, ping_url(key, slug, "start"))
    while True:
        if pulse is not None:
            try:
                await pulse()
            except Exception as exc:  # a failed pulse leaves the Telegram timestamp stale
                logger.warning(
                    event=EventNames.HEARTBEAT_PING_FAILED, error_type=type(exc).__name__
                )
        if key:
            action: PingAction = "" if is_ready() else "fail"
            await _ping_safely(send, ping_url(key, slug, action))
        await asyncio.sleep(interval)
