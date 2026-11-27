"""Telegram User snapshot — Bot API dan olingan kengaytirilgan profil (variant D)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TelegramUserSnapshot:
    """``/start`` va boshqa handlerlar uchun Telegram identity snapshot."""

    telegram_user_id: int
    username: str | None
    first_name: str | None
    last_name: str | None
    language_code: str | None
    is_bot: bool
    is_premium: bool | None
    added_to_attachment_menu: bool | None
    start_payload: str | None = None
