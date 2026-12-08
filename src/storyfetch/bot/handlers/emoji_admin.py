"""Admin command — configure emoji custom IDs in SQLite (runtime, no JSON hardcode)."""

from __future__ import annotations

import json
import re

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.bot.emojis.catalog import ui_emoji_alt
from storyfetch.bot.emojis.db_catalog import refresh_emoji_db_cache
from storyfetch.config.models import Settings
from storyfetch.core.container import Container
from storyfetch.db.models.emoji_catalog import (
    EmojiAltDefaultIndexModel,
    EmojiAltIdModel,
    EmojiUiKeyAltModel,
)


def _is_admin(settings: Settings, telegram_user_id: int) -> bool:
    return (
        telegram_user_id in settings.admin.root_admin_ids
        or telegram_user_id in settings.admin.admin_ids
    )


def _parse_first_group(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text)
    return m.group(1) if m else None


def _parse_ids_arg(args: str) -> list[str] | None:
    """
    Strict format: ids=[\"123\",\"456\"] (JSON-like list).
    We'll accept ids=[123,456] too by converting elements to strings.
    """

    raw = _parse_first_group(r"ids=([\[\{].*?[\]\}])(?=\s|$)", args)
    if raw is None:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        # Optional leniency for single-quoted JSON-like lists.
        try:
            parsed = json.loads(raw.replace("'", '"'))
        except json.JSONDecodeError:
            return None
    if not isinstance(parsed, list):
        return None
    out: list[str] = []
    for x in parsed:
        s = str(x).strip()
        if not re.fullmatch(r"\d+", s):
            return None
        out.append(s)
    return out


def _parse_command_args(args: str) -> dict[str, str]:
    # We intentionally keep parsing strict to avoid ambiguous formats.
    # Supported keys: alt, ui_key, defaultIndex, ids
    out: dict[str, str] = {}
    alt = _parse_first_group(r"alt=([^\s]+)", args)
    ui_key = _parse_first_group(r"ui_key=([^\s]+)", args)
    default_idx = _parse_first_group(r"defaultIndex=(\d+)", args)
    if alt:
        out["alt"] = alt
    if ui_key:
        out["ui_key"] = ui_key
    if default_idx:
        out["defaultIndex"] = default_idx
    return out


def _parse_ids_and_params(args: str) -> tuple[list[str] | None, dict[str, str]]:
    ids = _parse_ids_arg(args)
    params = _parse_command_args(args)
    return ids, params


async def _upsert_emoji_alt_settings(
    *,
    session: AsyncSession,
    alt: str,
    ids: list[str],
    default_index: int,
    ui_key: str | None,
) -> None:
    # Upsert ui_key->alt mapping (if provided).
    if ui_key is not None:
        row = await session.get(EmojiUiKeyAltModel, ui_key)
        if row is None:
            session.add(EmojiUiKeyAltModel(ui_key=ui_key, alt=alt))
        else:
            row.alt = alt

    # Upsert alt->idx->icon_custom_emoji_id for provided indices only (partial fill).
    for idx, icon_id in enumerate(ids):
        pk = (alt, idx)
        alt_id_row = await session.get(EmojiAltIdModel, pk)
        if alt_id_row is None:
            session.add(EmojiAltIdModel(alt=alt, idx=idx, icon_custom_emoji_id=icon_id))
        else:
            alt_id_row.icon_custom_emoji_id = icon_id

    # Upsert default index for this alt.
    default_row = await session.get(EmojiAltDefaultIndexModel, alt)
    if default_row is None:
        session.add(EmojiAltDefaultIndexModel(alt=alt, default_index=default_index))
    else:
        default_row.default_index = default_index

    await session.commit()


def create_emoji_admin_router() -> Router:
    router = Router(name="emoji_admin")

    @router.message(Command("emoji_set"))
    async def cmd_emoji_set(
        message: Message,
        command: CommandObject,
        container: Container,
    ) -> None:
        if message.from_user is None:
            return
        if not _is_admin(container.settings, message.from_user.id):
            return

        args_str = (command.args or "").strip()
        if not args_str:
            await message.answer(
                "Usage:\n"
                '/emoji_set alt=💳 ids=["123","456"] defaultIndex=0\n'
                "or\n"
                '/emoji_set ui_key=billing alt=💳 ids=["123","456"] defaultIndex=0\n'
            )
            return

        ids, params = _parse_ids_and_params(args_str)
        if not ids:
            await message.answer('Invalid `ids` format. Expected: ids=["123","456"]')
            return

        default_idx_raw = params.get("defaultIndex")
        if default_idx_raw is None:
            await message.answer("Missing `defaultIndex` (must be explicit).")
            return

        default_idx = int(default_idx_raw)
        if default_idx < 0 or default_idx >= len(ids):
            await message.answer(
                f"`defaultIndex` must be in [0..{len(ids) - 1}] for provided ids length."
            )
            return

        ui_key = params.get("ui_key")
        alt = params.get("alt")

        if ui_key is not None and alt is None:
            # ui_key_priority: derive alt from current ui_key mapping (or seed fallback).
            alt = ui_emoji_alt(ui_key).strip()
            if not alt:
                await message.answer("Could not resolve `alt` from `ui_key`. Provide `alt=...`.")
                return

        if alt is None:
            await message.answer("Missing `alt` (required when `ui_key` not provided).")
            return

        # Strict alt validation: non-empty trimmed string.
        alt = alt.strip()
        if not alt:
            await message.answer("`alt` must be non-empty.")
            return

        async with container.session_factory() as session:
            await _upsert_emoji_alt_settings(
                session=session,
                alt=alt,
                ids=ids,
                default_index=default_idx,
                ui_key=ui_key,
            )
            await refresh_emoji_db_cache(session)

        await message.answer(
            f"Emoji updated: alt={alt} defaultIndex={default_idx} (ui_key={ui_key or '-'})"
        )

    return router
