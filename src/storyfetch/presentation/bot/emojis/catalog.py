"""Custom emoji katalog — alt → icon_custom_emoji_id lookup + UI tugmalar."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from aiogram.types import InlineKeyboardButton

ButtonStyle = Literal["primary", "success", "danger"]

_SEED_DIR = Path(__file__).parent / "seed"
_CATALOG_PATH = _SEED_DIR / "RestrictedEmoji.json"
_MANIFEST_PATH = _SEED_DIR / "manifest.json"
_UI_PATH = _SEED_DIR / "ui_emojis.json"
_OVERRIDES_PATH = _SEED_DIR / "overrides.json"
_EMOJI_ID_BASE_PATH = _SEED_DIR / "emoji_id_base.json"

# Runtime DB cache (async-loaded during bootstrap/admin flows).
_DB_ALT_INDEX_TO_ID: dict[str, dict[int, str]] = {}
_DB_ALT_DEFAULT_INDEX: dict[str, int] = {}
_DB_UI_KEY_TO_ALT: dict[str, str] = {}


def _resolve_db_default_alt_icon_id(alt: str) -> str | None:
    """
    Resolve alt -> icon_custom_emoji_id using DB cache.

    defaultIndex tanlangan index’da ID yo‘q bo‘lsa, pastdan balandga (low→high)
    bo‘yicha birinchi mavjud ID olinadi.
    """

    alt_ids = _DB_ALT_INDEX_TO_ID.get(alt)
    if not alt_ids:
        return None

    default_idx = _DB_ALT_DEFAULT_INDEX.get(alt, 0)
    if alt_ids.get(default_idx):
        return alt_ids[default_idx]

    max_idx = max(alt_ids.keys(), default=-1)
    for i in range(0, max_idx + 1):
        if alt_ids.get(i):
            return alt_ids[i]
    return None


def set_db_emoji_cache(
    *,
    alt_index_to_id: dict[str, dict[int, str]],
    alt_default_index: dict[str, int],
    ui_key_to_alt: dict[str, str],
) -> None:
    """Replace in-memory emoji cache with DB-loaded overrides."""

    global _DB_ALT_INDEX_TO_ID, _DB_ALT_DEFAULT_INDEX, _DB_UI_KEY_TO_ALT
    _DB_ALT_INDEX_TO_ID = alt_index_to_id
    _DB_ALT_DEFAULT_INDEX = alt_default_index
    _DB_UI_KEY_TO_ALT = ui_key_to_alt


@lru_cache(maxsize=1)
def load_manifest() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def load_emoji_catalog() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def load_ui_emojis() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_UI_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def load_overrides() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_OVERRIDES_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def load_emoji_id_base() -> dict[str, Any]:
    """Centralized alt -> [icon_custom_emoji_id, ...] mapping."""
    data: dict[str, Any] = json.loads(_EMOJI_ID_BASE_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def _alt_index() -> dict[str, str]:
    """Unicode alt → icon_custom_emoji_id (birinchi topilgan)."""
    idx: dict[str, str] = {}
    for row in load_emoji_catalog().get("emojis", []):
        alt = str(row.get("alt") or "")
        cid = row.get("icon_custom_emoji_id")
        if alt and cid and alt not in idx:
            idx[alt] = str(cid)
    for alt, cid in load_overrides().get("by_alt", {}).items():
        if alt and cid:
            idx[str(alt)] = str(cid)
    for alt, cids in load_emoji_id_base().get("by_alt", {}).items():
        if not alt:
            continue
        # pick first id for compatibility with existing callers
        if isinstance(cids, list) and cids:
            idx[str(alt)] = str(cids[0])
        elif cids:
            idx[str(alt)] = str(cids)
    return idx


def _ui_entry(key: str) -> dict[str, Any]:
    entry = load_ui_emojis().get("ui", {}).get(key)
    if entry is None:
        return {}
    if isinstance(entry, str):
        return {"alt": entry}
    return dict(entry)


def emoji_icon_id(alt: str) -> str | None:
    """Unicode alt bo'yicha animated custom emoji ID."""
    if (db_icon := _resolve_db_default_alt_icon_id(alt)) is not None:
        return db_icon
    return _alt_index().get(alt)


def ui_icon_id(key: str) -> str | None:
    """UI kaliti → icon_custom_emoji_id (override → katalog → inline id)."""
    if (alt := _DB_UI_KEY_TO_ALT.get(key)) is not None:
        return emoji_icon_id(str(alt))
    override = load_overrides().get("by_ui_key", {}).get(key)
    if override:
        return str(override)
    entry = _ui_entry(key)
    inline_id = entry.get("icon_custom_emoji_id")
    if inline_id:
        return str(inline_id)
    alt = entry.get("alt")
    return emoji_icon_id(str(alt)) if alt else None


def ui_emoji_alt(key: str) -> str:
    """UI kaliti → Unicode fallback."""
    if (alt := _DB_UI_KEY_TO_ALT.get(key)) is not None:
        return str(alt)
    entry = _ui_entry(key)
    return str(entry.get("alt") or "")


def ui_style(key: str) -> ButtonStyle | None:
    """UI kaliti uchun Bot API 9.4 button style."""
    raw = _ui_entry(key).get("style")
    if raw == "primary":
        return "primary"
    if raw == "success":
        return "success"
    if raw == "danger":
        return "danger"
    return None


def tg_emoji_html(key: str, *, alt: str | None = None) -> str:
    """Xabar matnida animated emoji (<tg-emoji>) yoki Unicode fallback."""
    glyph = alt or ui_emoji_alt(key)
    cid = ui_icon_id(key) if alt is None else emoji_icon_id(alt)
    if cid and glyph:
        return f'<tg-emoji emoji-id="{cid}">{glyph}</tg-emoji>'
    return glyph


def build_inline_button(
    text: str,
    *,
    callback_data: str,
    ui_key: str | None = None,
    style: ButtonStyle | None = None,
) -> InlineKeyboardButton:
    """Styled inline tugma — custom emoji + fallback."""
    resolved_style = style
    icon_id: str | None = None
    if ui_key is not None:
        icon_id = ui_icon_id(ui_key)
        if resolved_style is None:
            resolved_style = ui_style(ui_key)
    if icon_id:
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            icon_custom_emoji_id=icon_id,
            style=resolved_style,
        )
    return InlineKeyboardButton(
        text=text,
        callback_data=callback_data,
        style=resolved_style,
    )


def build_inline_url_button(
    text: str,
    *,
    url: str,
    ui_key: str | None = None,
    style: ButtonStyle | None = None,
) -> InlineKeyboardButton:
    """URL inline tugma — custom emoji + fallback."""
    resolved_style = style
    icon_id: str | None = None
    if ui_key is not None:
        icon_id = ui_icon_id(ui_key)
        if resolved_style is None:
            resolved_style = ui_style(ui_key)
    if icon_id:
        return InlineKeyboardButton(
            text=text,
            url=url,
            icon_custom_emoji_id=icon_id,
            style=resolved_style,
        )
    return InlineKeyboardButton(text=text, url=url, style=resolved_style)


def clear_catalog_cache() -> None:
    """Test yoki admin override yangilanganda cache tozalash."""
    load_manifest.cache_clear()
    load_emoji_catalog.cache_clear()
    load_ui_emojis.cache_clear()
    if hasattr(load_overrides, "cache_clear"):
        load_overrides.cache_clear()
    if hasattr(load_emoji_id_base, "cache_clear"):
        load_emoji_id_base.cache_clear()
    _alt_index.cache_clear()


def emoji_icon_ids(alt: str) -> list[str]:
    """Return all icon_custom_emoji_ids for an alt (from base + catalog duplicates)."""
    # Base is authoritative for alt -> list.
    base = load_emoji_id_base().get("by_alt", {}).get(alt)
    if isinstance(base, list):
        return [str(x) for x in base if str(x).strip()]
    if isinstance(base, str):
        return [base]

    # Fallback: scan catalog and overrides for matching alt.
    ids: list[str] = []
    for row in load_emoji_catalog().get("emojis", []):
        if str(row.get("alt") or "") == alt:
            cid = row.get("icon_custom_emoji_id")
            if cid:
                ids.append(str(cid))
    # overrides by_alt are single id (if present)
    override_map = load_overrides().get("by_alt", {})
    if override_map.get(alt):
        ids.insert(0, str(override_map[alt]))
    # de-dup preserving order
    seen: set[str] = set()
    out: list[str] = []
    for x in ids:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
