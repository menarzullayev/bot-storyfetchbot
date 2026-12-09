"""Local health endpoints: /health, /ready (DB + recent Telegram call), /metrics (0008.22)."""

from __future__ import annotations

import time
from collections.abc import Callable

from aiohttp import web
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest

from storyfetch.shared.logging.context_aiohttp import aiohttp_log_context

READY_GAUGE = Gauge("storyfetch_ready", "1 when /ready is healthy")
TELEGRAM_LAST_OK = Gauge(
    "storyfetch_telegram_last_ok_timestamp_seconds",
    "Unix time of the last successful Telegram call (the minute getMe pulse)",
)

MAX_TELEGRAM_SILENCE_S = 300.0


class Readiness:
    """Readiness from the minute loop: the database check (SELECT 1) and the Telegram pulse (getMe).

    Both are live: a failure later on turns /ready to 503 and the heartbeat's ping to /fail.
    """

    def __init__(
        self,
        *,
        max_silence_s: float = MAX_TELEGRAM_SILENCE_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_silence_s = max_silence_s
        self._clock = clock
        self._db_ok = False
        self._last_ok: float | None = None

    def set_db(self, ok: bool) -> None:
        self._db_ok = ok

    def record_telegram_ok(self) -> None:
        self._last_ok = self._clock()
        TELEGRAM_LAST_OK.set(time.time())

    def is_ready(self) -> bool:
        ready = (
            self._db_ok
            and self._last_ok is not None
            and self._clock() - self._last_ok < self._max_silence_s
        )
        READY_GAUGE.set(1 if ready else 0)
        return ready


READINESS = Readiness()


def build_app(readiness: Readiness) -> web.Application:
    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    async def ready(_: web.Request) -> web.Response:
        ok = readiness.is_ready()
        return web.json_response({"ready": ok}, status=200 if ok else 503)

    async def metrics(_: web.Request) -> web.Response:
        return web.Response(body=generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})

    app = web.Application(middlewares=[aiohttp_log_context])
    app.router.add_get("/health", health)
    app.router.add_get("/ready", ready)
    app.router.add_get("/metrics", metrics)
    return app


async def start_health_server(readiness: Readiness, port: int) -> web.AppRunner:
    """Serve on 127.0.0.1 only; the caller keeps the runner and cleans it up."""
    runner = web.AppRunner(build_app(readiness))
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", port).start()
    return runner
