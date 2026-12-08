"""Tests for .env upsert helper."""

from __future__ import annotations

from pathlib import Path

from storyfetch.shared.config.env_file import upsert_env_var


def test_upsert_env_var_updates_existing_key(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "FOO=bar\nTEST_USERBOT_SESSION_STRING=old\nBAZ=qux\n",
        encoding="utf-8",
    )

    replaced = upsert_env_var(env, "TEST_USERBOT_SESSION_STRING", "new_session")

    assert replaced is True
    text = env.read_text(encoding="utf-8")
    assert "TEST_USERBOT_SESSION_STRING=new_session" in text
    assert "old" not in text
    assert "FOO=bar" in text
    assert "BAZ=qux" in text


def test_upsert_env_var_updates_commented_key(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("# ROOT_USERBOT_SESSION_STRING=\n", encoding="utf-8")

    replaced = upsert_env_var(env, "ROOT_USERBOT_SESSION_STRING", "sess123")

    assert replaced is True
    assert env.read_text(encoding="utf-8").strip() == "ROOT_USERBOT_SESSION_STRING=sess123"


def test_upsert_env_var_appends_missing_key(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("MASTER_BOT_TOKEN=abc\n", encoding="utf-8")

    replaced = upsert_env_var(env, "TEST_USERBOT_SESSION_STRING", "sess456")

    assert replaced is False
    text = env.read_text(encoding="utf-8")
    assert text.endswith("TEST_USERBOT_SESSION_STRING=sess456\n")
    assert "MASTER_BOT_TOKEN=abc" in text
