"""Telegram User → domain snapshot (Bot API)."""

from __future__ import annotations

from aiogram.types import User as TelegramUser

from storyfetch.modules.account.domain.user_snapshot import TelegramUserSnapshot

_START_PAYLOAD_MAX_LEN = 64


def normalize_start_payload(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    return cleaned[:_START_PAYLOAD_MAX_LEN]


def telegram_user_snapshot(
    user: TelegramUser,
    *,
    start_payload: str | None = None,
) -> TelegramUserSnapshot:
    return TelegramUserSnapshot(
        telegram_user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        language_code=user.language_code,
        is_bot=user.is_bot,
        is_premium=user.is_premium,
        added_to_attachment_menu=user.added_to_attachment_menu,
        start_payload=normalize_start_payload(start_payload),
    )
