"""Entry point: monitoring starts before polling and always stops, even when polling fails."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import storyfetch.__main__ as entry


def _settings() -> Any:
    return SimpleNamespace(app=SimpleNamespace(env="dev", version="0.1.0"))


async def test_run_starts_monitoring_then_polls_and_always_cleans_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []

    async def boot(settings: Any) -> str:
        calls.append("bootstrap")
        return "container"

    async def start(settings: Any, *, environment: str, release: str) -> None:
        calls.append(("start_monitoring", environment, release))

    async def poll(container: str) -> None:
        calls.append(("poll", container))
        msg = "polling failed"
        raise RuntimeError(msg)

    async def stop() -> None:
        calls.append("stop_monitoring")

    async def shutdown() -> None:
        calls.append("shutdown")

    monkeypatch.setattr(entry, "load_settings", _settings)
    monkeypatch.setattr(entry, "bootstrap", boot)
    monkeypatch.setattr(entry, "start_monitoring", start)
    monkeypatch.setattr(entry, "run_polling", poll)
    monkeypatch.setattr(entry, "stop_monitoring", stop)
    monkeypatch.setattr(entry, "shutdown_application", shutdown)

    with pytest.raises(RuntimeError, match="polling failed"):
        await entry.run()

    assert calls == [
        "bootstrap",
        ("start_monitoring", "dev", "0.1.0"),
        ("poll", "container"),
        "stop_monitoring",
        "shutdown",
    ]


def test_main_treats_ctrl_c_as_clean_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    async def interrupted() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(entry, "run", interrupted)
    entry.main()
