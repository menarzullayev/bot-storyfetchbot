#!/usr/bin/env python3
"""Dev loop: tozalash → bot → /start probe → qisqa xulosa.

Development muhitida takrorlanadigan jarayon:
  uv run python scripts/dev_fresh_start_probe.py
  uv run python scripts/dev_fresh_start_probe.py --persona test --wait 8
  uv run python scripts/dev_fresh_start_probe.py --no-start-bot   # bot allaqachon ishlayapti
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from storyfetch.config.loader import load_settings  # noqa: E402
from storyfetch.diagnostics.e2e_probe import count_custom_emoji_entities  # noqa: E402

LOG_PATH = ROOT / "logs" / "app.log"
PID_PATH = ROOT / "data" / "diagnostics" / "dev-bot.pid"
CAPTURE_PATH = ROOT / "data" / "diagnostics" / "probe-start-e2e-bot.jsonl"
PROBE_JSON = ROOT / "data" / "diagnostics" / "probe-start-only-test.json"
POLL_TIMEOUT = 45


def _sqlite_db_paths(database_url: str) -> list[Path]:
    if "sqlite" not in database_url:
        return []
    if ":///" in database_url:
        raw = database_url.split(":///", 1)[1]
    elif "://" in database_url:
        raw = database_url.split("://", 1)[1]
    else:
        return []
    base = (ROOT / raw).resolve() if not raw.startswith("/") else Path(raw)
    return [base, Path(f"{base}-wal"), Path(f"{base}-shm")]


def _log(msg: str) -> None:
    print(msg, flush=True)


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    _log(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def _pkill_bot() -> None:
    subprocess.run(
        ["pkill", "-9", "-f", "python.*storyfetch"],
        cwd=ROOT,
        check=False,
    )
    time.sleep(1)
    if PID_PATH.is_file():
        PID_PATH.unlink()


def _wipe_artifacts(database_url: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CAPTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    for path in _sqlite_db_paths(database_url):
        path.unlink(missing_ok=True)
    LOG_PATH.unlink(missing_ok=True)
    CAPTURE_PATH.unlink(missing_ok=True)


def _migrate() -> None:
    _run(["uv", "run", "alembic", "upgrade", "head"])


def _user_count(database_url: str) -> int:
    paths = _sqlite_db_paths(database_url)
    if not paths:
        return -1
    db = paths[0]
    if not db.is_file():
        return 0
    result = subprocess.run(
        ["sqlite3", str(db), "SELECT COUNT(*) FROM users;"],
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip())


def _start_bot(capture_path: Path) -> int:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["STORYFETCH_E2E_CAPTURE_PATH"] = str(capture_path)
    with LOG_PATH.open("ab") as log_file:
        proc = subprocess.Popen(
            ["uv", "run", "python", "-m", "storyfetch"],
            cwd=ROOT,
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    PID_PATH.write_text(str(proc.pid), encoding="utf-8")
    _log(f"Bot started pid={proc.pid} → {LOG_PATH}")
    return proc.pid


def _wait_for_polling(timeout: int = POLL_TIMEOUT) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if LOG_PATH.is_file():
            text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
            if "Run polling for bot" in text:
                _log("Bot ready: Run polling")
                return
            if "Traceback" in text and "Error" in text:
                tail = "\n".join(text.splitlines()[-20:])
                msg = f"Bot failed to start:\n{tail}"
                raise RuntimeError(msg)
        time.sleep(1)
    msg = f"Timeout waiting for bot polling ({timeout}s). Check {LOG_PATH}"
    raise TimeoutError(msg)


def _run_probe(persona: str, wait: int, capture_path: Path) -> None:
    env = os.environ.copy()
    env["STORYFETCH_E2E_CAPTURE_PATH"] = str(capture_path)
    _run(
        [
            "uv",
            "run",
            "python",
            "scripts/probe_start_only.py",
            persona,
            "--wait",
            str(wait),
        ],
        env=env,
    )


def _iter_keyboard_buttons(keyboard_rows: list[Any]) -> list[dict[str, Any]]:
    """Flatten inline_keyboard — nested rows (current) or legacy flat list."""
    if not keyboard_rows:
        return []
    if isinstance(keyboard_rows[0], list):
        return [
            btn
            for row in keyboard_rows
            if isinstance(row, list)
            for btn in row
            if isinstance(btn, dict)
        ]
    return [btn for btn in keyboard_rows if isinstance(btn, dict)]


def _updates_button(buttons: list[dict[str, Any]]) -> dict[str, Any] | None:
    for btn in buttons:
        if btn.get("url"):
            return btn
    return None


def _summarize() -> dict[str, Any]:
    if not PROBE_JSON.is_file():
        return {"ok": False, "error": f"missing {PROBE_JSON}"}
    payload = json.loads(PROBE_JSON.read_text(encoding="utf-8"))
    result = payload.get("result", {})
    sent_id = (result.get("sent_message") or {}).get("id")
    start = result.get("client_view", {}).get("bot_messages_after_start", [])
    if sent_id is not None:
        start = [msg for msg in start if (msg.get("id") or 0) > sent_id]
    welcome = start[0] if start else None
    keyboard_rows = (welcome or {}).get("inline_keyboard") or []
    flat_buttons = _iter_keyboard_buttons(keyboard_rows)
    if keyboard_rows and isinstance(keyboard_rows[0], list):
        button_rows = [
            [b.get("text") for b in row]
            for row in keyboard_rows
            if isinstance(row, list)
        ]
    else:
        button_rows = [[b.get("text") for b in flat_buttons]]
    updates_btn = _updates_button(flat_buttons)
    updates_icon_id = (updates_btn or {}).get("icon_custom_emoji_id")
    entities = (welcome or {}).get("entities") or []
    section_custom_emoji_count = (welcome or {}).get("text_custom_emoji_count")
    if section_custom_emoji_count is None:
        section_custom_emoji_count = count_custom_emoji_entities(entities)
    text_html = (welcome or {}).get("text_html") or ""
    return {
        "ok": result.get("ok"),
        "message_id": welcome.get("id") if welcome else None,
        "text": welcome.get("text") if welcome else None,
        "button_rows": button_rows,
        "keyboard_row_count": (welcome or {}).get("inline_keyboard_row_count"),
        "section_custom_emoji_count": section_custom_emoji_count,
        "has_section_custom_emoji": section_custom_emoji_count >= 2,
        "text_html_has_tg_emoji": "<tg-emoji" in text_html if text_html else None,
        "updates_has_icon": updates_icon_id is not None,
        "updates_icon_id": updates_icon_id,
        "probe_json": str(PROBE_JSON),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Dev: wipe DB/logs, start bot, /start probe")
    parser.add_argument("--persona", choices=("test", "root"), default="test")
    parser.add_argument("--wait", type=int, default=8)
    parser.add_argument(
        "--no-start-bot",
        action="store_true",
        help="Bot allaqachon ishlayapti — faqat tozalash + probe",
    )
    parser.add_argument(
        "--skip-wipe",
        action="store_true",
        help="Bazani/logni o'chirmaslik (faqat probe)",
    )
    parser.add_argument(
        "--prepare-only",
        action="store_true",
        help="Faqat tozalash + migrate + bot start (probe yo'q)",
    )
    args = parser.parse_args()

    settings = load_settings()
    db_url = settings.database.url

    if not args.skip_wipe:
        _log("== 1/5 Stop bot ==")
        _pkill_bot()
        _log("== 2/5 Wipe DB + logs ==")
        _wipe_artifacts(db_url)
        _log("== 3/5 Alembic migrate ==")
        _migrate()
        users = _user_count(db_url)
        _log(f"users={users}")

    if not args.no_start_bot:
        _log("== 4/5 Start bot ==")
        _start_bot(CAPTURE_PATH)
        _wait_for_polling()
    else:
        _log("== 4/5 Skip bot start (--no-start-bot) ==")

    if args.prepare_only:
        _log("Prepare-only: probe o'tkazib yuborildi")
        return

    _log("== 5/5 /start probe ==")
    _run_probe(args.persona, args.wait, CAPTURE_PATH)

    summary = _summarize()
    users_after = _user_count(db_url)
    _log("\n" + "=" * 60)
    _log("DEV FRESH START — SUMMARY")
    _log("=" * 60)
    _log(f"ok:              {summary.get('ok')}")
    _log(f"users in DB:     {users_after}")
    _log(f"welcome msg id:  {summary.get('message_id')}")
    _log(
        f"section emojis:  {summary.get('has_section_custom_emoji')} "
        f"({summary.get('section_custom_emoji_count')} custom_emoji entities)"
    )
    if (welcome_text_html := summary.get("text_html_has_tg_emoji")) is not None:
        _log(f"text_html tg-emoji: {welcome_text_html}")
    _log(f"updates icon:    {summary.get('updates_has_icon')} ({summary.get('updates_icon_id')})")
    if not summary.get("has_section_custom_emoji"):
        msg = (
            "Welcome message has fewer than 2 custom_emoji entities in probe JSON "
            f"(got {summary.get('section_custom_emoji_count')})"
        )
        raise RuntimeError(msg)
    if not summary.get("updates_has_icon"):
        msg = "Updates URL button missing icon_custom_emoji_id in probe JSON"
        raise RuntimeError(msg)
    row_count = summary.get("keyboard_row_count")
    if row_count is not None:
        _log(f"keyboard rows:   {row_count}")
    for i, row in enumerate(summary.get("button_rows") or [], start=1):
        _log(f"  Row{i}:          {row}")
    _log(f"probe JSON:      {summary.get('probe_json')}")
    if summary.get("text"):
        _log("-" * 60)
        _log(summary["text"][:1200])
    _log("=" * 60)


if __name__ == "__main__":
    main()
