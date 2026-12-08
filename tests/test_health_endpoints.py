"""Health endpoints: liveness, readiness from DB and Telegram recency, metrics, 127.0.0.1 bind."""

from __future__ import annotations

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestClient, TestServer

from storyfetch.runtime.health import Readiness, build_app, start_health_server


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def readiness(clock: FakeClock) -> Readiness:
    return Readiness(max_silence_s=300.0, clock=clock)


async def _client(readiness: Readiness) -> TestClient[web.Request, web.Application]:
    client = TestClient(TestServer(build_app(readiness)))
    await client.start_server()
    return client


async def test_health_is_always_ok_without_external_calls(readiness: Readiness) -> None:
    client = await _client(readiness)
    try:
        resp = await client.get("/health")
        assert resp.status == 200
        assert await resp.json() == {"status": "ok"}
    finally:
        await client.close()


async def test_ready_needs_db_and_recent_telegram_update(
    readiness: Readiness, clock: FakeClock
) -> None:
    client = await _client(readiness)
    try:
        assert (await client.get("/ready")).status == 503  # DB not checked yet

        readiness.set_db(True)
        assert (await client.get("/ready")).status == 503  # no Telegram update yet

        readiness.record_telegram_ok()
        resp = await client.get("/ready")
        assert resp.status == 200
        assert await resp.json() == {"ready": True}

        clock.now += 301  # silent for longer than 5 minutes
        assert (await client.get("/ready")).status == 503
    finally:
        await client.close()


async def test_metrics_expose_low_cardinality_gauges(readiness: Readiness) -> None:
    readiness.set_db(True)
    readiness.record_telegram_ok()
    readiness.is_ready()
    client = await _client(readiness)
    try:
        resp = await client.get("/metrics")
        body = await resp.text()
        assert resp.status == 200
        assert "storyfetch_ready 1.0" in body
        assert "storyfetch_telegram_last_ok_timestamp_seconds" in body
        assert "user_id" not in body
    finally:
        await client.close()


async def test_health_server_binds_only_to_loopback() -> None:
    runner = await start_health_server(Readiness(), 0)
    try:
        host, port = runner.addresses[0][:2]
        assert host == "127.0.0.1"
        async with (
            ClientSession() as session,
            session.get(f"http://127.0.0.1:{port}/health") as resp,
        ):
            assert resp.status == 200
    finally:
        await runner.cleanup()
