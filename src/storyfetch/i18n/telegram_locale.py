"""Telegram language_code → StoryFetch locale."""

from __future__ import annotations

from typing import Any

from aiogram.types import CallbackQuery, Message, TelegramObject, Update

from storyfetch.config.models import LocaleCode
from storyfetch.i18n.loader import available_locales

_DEFAULT_LOCALE: LocaleCode = "uz"
_EVENT_FROM_USER_KEY = "event_from_user"


def resolve_locale_from_telegram(language_code: str | None) -> LocaleCode:
    """Telegram User.language_code dan locale (H onboarding auto-detect)."""
    if not language_code:
        return _DEFAULT_LOCALE
    code = language_code.split("-", maxsplit=1)[0].lower()
    available = available_locales()
    if code in available:
        return code  # type: ignore[return-value]
    return _DEFAULT_LOCALE


def extract_telegram_identity(
    event: TelegramObject,
    data: dict[str, Any],
) -> tuple[int | None, str | None]:
    """User id va language_code — Update yoki Message/CallbackQuery dan."""
    from_user = data.get(_EVENT_FROM_USER_KEY)
    if from_user is not None:
        return from_user.id, from_user.language_code

    if isinstance(event, Message) and event.from_user is not None:
        return event.from_user.id, event.from_user.language_code
    if isinstance(event, CallbackQuery) and event.from_user is not None:
        return event.from_user.id, event.from_user.language_code
    if isinstance(event, Update):
        if event.message and event.message.from_user is not None:
            return event.message.from_user.id, event.message.from_user.language_code
        if event.callback_query and event.callback_query.from_user is not None:
            return event.callback_query.from_user.id, event.callback_query.from_user.language_code
    return None, None
