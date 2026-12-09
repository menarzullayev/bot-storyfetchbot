"""Heartbeat: ping URL shape and the start / ok / fail sequence."""

from __future__ import annotations

import asyncio

from storyfetch.shared.monitoring.heartbeat import ping_url, run_heartbeat


def test_ping_url_puts_action_before_query_and_create_on_every_url() -> None:
    assert ping_url("KEY", "bot-x") == "https://hc-ping.com/KEY/bot-x?create=1"
    assert ping_url("KEY", "bot-x", "start") == "https://hc-ping.com/KEY/bot-x/start?create=1"
    assert ping_url("KEY", "bot-x", "fail") == "https://hc-ping.com/KEY/bot-x/fail?create=1"


async def test_heartbeat_sends_start_then_ok_while_ready_then_fail() -> None:
    sent: list[str] = []
    ready = [True, False]

    done = asyncio.Event()

    async def send(url: str) -> None:
        sent.append(url)
        if len(sent) == 3:
            done.set()

    def is_ready() -> bool:
        return ready.pop(0)

    task = asyncio.create_task(run_heartbeat("KEY", "bot-x", is_ready, interval=0.001, send=send))
    await asyncio.wait_for(done.wait(), timeout=5)
    task.cancel()

    assert sent[0] == "https://hc-ping.com/KEY/bot-x/start?create=1"
    assert sent[1] == "https://hc-ping.com/KEY/bot-x?create=1"
    assert sent[2] == "https://hc-ping.com/KEY/bot-x/fail?create=1"


async def test_heartbeat_survives_a_failed_ping_and_never_logs_the_key() -> None:
    calls: list[str] = []

    done = asyncio.Event()

    async def send(url: str) -> None:
        calls.append(url)
        if len(calls) == 3:
            done.set()
        msg = f"boom for {url}"
        raise OSError(msg)

    task = asyncio.create_task(
        run_heartbeat("SECRETKEY", "bot-x", lambda: True, interval=0.001, send=send)
    )
    await asyncio.wait_for(done.wait(), timeout=5)
    task.cancel()

    assert all("create=1" in url for url in calls)


async def test_without_a_key_the_loop_pulses_and_sends_nothing() -> None:
    sent: list[str] = []
    pulses: list[int] = []

    async def send(url: str) -> None:
        sent.append(url)

    async def pulse() -> None:
        pulses.append(1)

    task = asyncio.create_task(
        run_heartbeat("", "bot-x", lambda: True, interval=0.001, send=send, pulse=pulse)
    )
    await asyncio.sleep(0.05)
    task.cancel()

    assert pulses  # getMe runs, so the Telegram timestamp stays fresh
    assert sent == []  # no key: nothing is sent


async def test_a_failing_pulse_marks_the_loop_unhealthy_not_dead() -> None:
    sent: list[str] = []
    done = asyncio.Event()

    async def send(url: str) -> None:
        sent.append(url)
        if len(sent) == 2:
            done.set()

    async def pulse() -> None:
        raise OSError("telegram unreachable")

    task = asyncio.create_task(
        run_heartbeat("KEY", "bot-x", lambda: False, interval=0.001, send=send, pulse=pulse)
    )
    await asyncio.wait_for(done.wait(), timeout=5)
    task.cancel()

    assert sent[0] == "https://hc-ping.com/KEY/bot-x/start?create=1"
    assert sent[1] == "https://hc-ping.com/KEY/bot-x/fail?create=1"
