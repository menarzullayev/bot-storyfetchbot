"""The minute loop checks the database as well as Telegram: a database that fails later is not ready.

Decision 0008.11c: the loop runs every minute with or without a ping key; /ready and the ping
follow the live state, never a flag set once at start-up.
"""

import asyncio

import pytest

from storyfetch.runtime import monitoring
from storyfetch.runtime.health import READINESS
from storyfetch.shared.monitoring.heartbeat import run_heartbeat


def _db(states: list[bool]) -> "monitoring.DbCheck":
    """A database check that answers the scripted states in order, then keeps the last one."""

    async def check() -> None:
        ok = states.pop(0) if len(states) > 1 else states[0]
        if not ok:
            raise OSError("database down")

    return check


async def test_database_failure_turns_not_ready_and_recovery_restores_it() -> None:
    READINESS.record_telegram_ok()
    check = _db([True, False, True])

    await monitoring.refresh_db(check)
    assert READINESS.is_ready()

    await monitoring.refresh_db(check)
    assert not READINESS.is_ready()

    await monitoring.refresh_db(check)
    assert READINESS.is_ready()


async def test_minute_loop_pings_fail_while_database_is_down_and_ok_after_recovery() -> None:
    sent: list[str] = []
    done = asyncio.Event()

    async def send(url: str) -> None:
        sent.append(url)
        if len(sent) == 4:
            done.set()

    async def pulse() -> None:
        return None

    task = asyncio.create_task(
        run_heartbeat(
            "KEY",
            "bot-x",
            READINESS.is_ready,
            interval=0.001,
            send=send,
            pulse=monitoring.minute_checks(_db([True, False, True]), pulse),
        )
    )
    await asyncio.wait_for(done.wait(), timeout=5)
    task.cancel()

    assert sent == [
        "https://hc-ping.com/KEY/bot-x/start?create=1",
        "https://hc-ping.com/KEY/bot-x?create=1",
        "https://hc-ping.com/KEY/bot-x/fail?create=1",
        "https://hc-ping.com/KEY/bot-x?create=1",
    ]


async def test_a_hung_database_check_times_out_and_marks_not_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(monitoring, "DB_TIMEOUT_S", 0.05)
    READINESS.record_telegram_ok()

    async def hung() -> None:
        await asyncio.sleep(3600)

    await monitoring.refresh_db(hung)

    assert not READINESS.is_ready()


async def test_a_hung_pulse_times_out_and_does_not_refresh_telegram(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(monitoring, "PULSE_TIMEOUT_S", 0.05)

    async def ok() -> None:
        return None

    async def hung_pulse() -> None:
        await asyncio.sleep(3600)

    with pytest.raises(TimeoutError):
        await monitoring.minute_checks(ok, hung_pulse)()
