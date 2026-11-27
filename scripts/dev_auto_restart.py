#!/usr/bin/env python3
"""
Dev: auto-restart bot on code changes.

Kuzatadi:
  - src/storyfetch/**/*.py
  - src/storyfetch/i18n/locales/**
  - src/storyfetch/bot/emojis/seed/**
  - alembic/**

Foydalanish:
  uv run python scripts/dev_auto_restart.py

To'xtatish:
  Ctrl+C
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]


def _iter_files(paths: Iterable[Path]) -> list[Path]:
    out: list[Path] = []
    for base in paths:
        if base.is_file():
            out.append(base)
            continue
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                out.append(p)
    return out


def _initial_mtimes(files: Iterable[Path]) -> dict[Path, float]:
    mt: dict[Path, float] = {}
    for p in files:
        try:
            mt[p] = p.stat().st_mtime
        except FileNotFoundError:
            continue
    return mt


def _any_change(old: dict[Path, float], files: list[Path]) -> bool:
    for p in files:
        try:
            m = p.stat().st_mtime
        except FileNotFoundError:
            # Added/removed files => restart.
            return True
        if old.get(p) != m:
            return True
    return False


@dataclass(frozen=True)
class WatchedConfig:
    src_dir: Path
    alembic_dir: Path

    interval_seconds: float
    restart_grace_seconds: float


def _start_bot() -> subprocess.Popen[bytes]:
    # Use the same entry as production: `python -m storyfetch`.
    cmd = ["uv", "run", "python", "-m", "storyfetch"]
    return subprocess.Popen(
        cmd,
        cwd=ROOT,
        env=os.environ.copy(),
        # Inherit stdout/stderr to avoid fd issues under `timeout` / tooling.
        stdout=None,
        stderr=None,
        start_new_session=True,
    )


def _stop_proc(proc: subprocess.Popen[bytes], grace_seconds: float) -> None:
    if proc.poll() is not None:
        return
    try:
        proc.send_signal(signal.SIGTERM)
    except Exception:
        pass
    deadline = time.monotonic() + grace_seconds
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return
        time.sleep(0.1)
    try:
        proc.kill()
    except Exception:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-restart bot on code changes")
    parser.add_argument("--interval", type=float, default=1.0, help="Polling interval")
    parser.add_argument(
        "--grace",
        type=float,
        default=5.0,
        help="Grace seconds before SIGKILL",
    )
    args = parser.parse_args()

    watched = WatchedConfig(
        src_dir=ROOT / "src" / "storyfetch",
        alembic_dir=ROOT / "alembic",
        interval_seconds=args.interval,
        restart_grace_seconds=args.grace,
    )

    # Keep a stable watched file list; new files will force restart.
    watch_roots: list[Path] = [
        watched.src_dir / "i18n" / "locales",
        watched.src_dir / "bot" / "emojis" / "seed",
        watched.src_dir,
        watched.alembic_dir,
    ]
    files = _iter_files(watch_roots)
    mtimes = _initial_mtimes(files)

    print(f"[auto-restart] watching {len(files)} files")
    print("[auto-restart] starting bot...")
    proc = _start_bot()

    try:
        while True:
            time.sleep(watched.interval_seconds)

            if _any_change(mtimes, files):
                print("[auto-restart] change detected — restarting bot...")
                _stop_proc(proc, watched.restart_grace_seconds)
                mtimes = _initial_mtimes(files)
                proc = _start_bot()
            else:
                # Update mtimes without restart.
                # (Prevents rebuild loops if some files touch mtime frequently.)
                for p in files:
                    try:
                        mtimes[p] = p.stat().st_mtime
                    except FileNotFoundError:
                        pass
    except KeyboardInterrupt:
        print("\n[auto-restart] stopping...")
    finally:
        _stop_proc(proc, watched.restart_grace_seconds)


if __name__ == "__main__":
    main()

