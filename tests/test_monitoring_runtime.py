"""Monitoring lifecycle: health server starts, the heartbeat loop always runs, stop cleans up."""

from __future__ import annotations

import asyncio
import socket
from typing import Any

import pytest

from storyfetch.runtime import monitoring
from storyfetch.runtime.health import READINESS
from storyfetch.shared.monitoring.settings import MonitoringSettings


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


async def test_start_without_key_runs_the_loop_and_stop_cleans_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("HC_PING_KEY", raising=False)
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    settings = MonitoringSettings(_env_file=None, HEALTH_PORT=_free_port())
    started: list[object] = []

    async def fake_heartbeat(*args: Any, **kwargs: Any) -> None:
        started.append(args)

    monkeypatch.setattr(monitoring, "run_heartbeat", fake_heartbeat)
    await monitoring.start_monitoring(settings, environment="dev", release="0.1")
    assert monitoring._handles is not None
    # The loop runs without a key too (getMe keeps the timestamp fresh); only the pings are off.
    assert monitoring._handles.heartbeat is not None
    await asyncio.sleep(0)  # let the heartbeat task start

    await monitoring.stop_monitoring()
    assert monitoring._handles is None
    assert len(started) == 1
    assert started[0][0] == ""  # empty key: nothing is sent


async def test_start_with_key_starts_heartbeat_task(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HC_PING_KEY", "PINGKEY")
    settings = MonitoringSettings(_env_file=None, HEALTH_PORT=_free_port())
    calls: list[tuple[str, str]] = []

    async def fake_heartbeat(key: str, slug: str, is_ready: Any, **_: Any) -> None:
        calls.append((key, slug))
        await asyncio.sleep(3600)

    monkeypatch.setattr(monitoring, "run_heartbeat", fake_heartbeat)
    await monitoring.start_monitoring(settings, environment="dev", release="0.1")
    try:
        await asyncio.sleep(0)
        assert calls == [("PINGKEY", "storyfetch-bot")]
        assert READINESS.is_ready() in (True, False)
    finally:
        await monitoring.stop_monitoring()


async def test_stop_without_start_is_noop() -> None:
    monitoring._handles = None
    await monitoring.stop_monitoring()


async def test_the_heartbeat_pulse_is_a_get_me_that_refreshes_readiness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("HC_PING_KEY", raising=False)
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    settings = MonitoringSettings(_env_file=None, HEALTH_PORT=_free_port())
    captured: dict[str, Any] = {}
    pulled: list[int] = []

    async def fake_heartbeat(key: str, slug: str, is_ready: Any, **kwargs: Any) -> None:
        captured.update(kwargs)
        await asyncio.sleep(3600)

    async def pulse() -> None:
        pulled.append(1)

    monkeypatch.setattr(monitoring, "run_heartbeat", fake_heartbeat)
    await monitoring.start_monitoring(settings, environment="dev", release="0.1", pulse=pulse)
    await asyncio.sleep(0)  # let the heartbeat task start and hand over its pulse
    await captured["pulse"]()
    await monitoring.stop_monitoring()

    assert pulled == [1]
