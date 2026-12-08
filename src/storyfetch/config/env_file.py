"""``.env`` faylida kalit-qiymat yangilash (E2E userbot login)."""

from __future__ import annotations

import re
from pathlib import Path


def upsert_env_var(path: Path, key: str, value: str) -> bool:
    """``KEY=value`` qatorini yangilash yoki fayl oxiriga qo'shish.

    Returns:
        True — mavjud qator yangilandi; False — yangi qator qo'shildi.
    """
    lines: list[str] = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    assignment = f"{key}={value}"
    pattern = re.compile(rf"^#?\s*{re.escape(key)}\s*=")

    replaced = False
    updated: list[str] = []
    for line in lines:
        if pattern.match(line):
            updated.append(assignment)
            replaced = True
        else:
            updated.append(line)

    if not replaced:
        if updated and updated[-1].strip():
            updated.append("")
        updated.append(f"# {key} — E2E userbot (scripts/login_userbot_env.py)")
        updated.append(assignment)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(updated) + "\n", encoding="utf-8")
    return replaced
