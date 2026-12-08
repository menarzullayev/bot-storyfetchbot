"""Bot middlewares."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from storyfetch.runtime.container import Container
from storyfetch.shared.config.models import LocaleCode
from storyfetch.shared.i18n.loader import I18n
from storyfetch.shared.i18n.telegram_locale import (
    extract_telegram_identity,
    resolve_locale_from_telegram,
)
from storyfetch.shared.logging import EventNames, get_logger


async def resolve_user_locale(
    event: TelegramObject,
    container: Container,
    data: dict[str, Any],
) -> LocaleCode:
    """DB locale yoki Telegram language_code (yangi user)."""
    telegram_user_id, language_code = extract_telegram_identity(event, data)
    if telegram_user_id is None:
        return container.settings.i18n.default_locale

    user = await container.services.user_bootstrap.get_by_telegram_user_id(telegram_user_id)
    if user is not None:
        return user.language
    return resolve_locale_from_telegram(language_code)


class InjectContainerMiddleware(BaseMiddleware):
    """DI container, locale va ``t()`` — bitta joyda (til nomuvofiqligi oldini oladi)."""

    def __init__(self, container: Container) -> None:
        self._container = container

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        i18n: I18n = self._container.i18n
        data["container"] = self._container
        data["services"] = self._container.services
        data["i18n"] = i18n
        locale = await resolve_user_locale(event, self._container, data)
        data["locale"] = locale

        # If caller passes `locale=...` in kwargs, it should override middleware locale.
        # (Important for multi-language widgets like Language picker.)
        def _t(key: str, **kwargs: Any) -> str:
            override_locale = kwargs.pop("locale", None)
            return i18n.t(
                key, locale=override_locale if override_locale is not None else locale, **kwargs
            )

        data["t"] = _t
        return await handler(event, data)


class LoggingMiddleware(BaseMiddleware):
    """Structured logging for incoming bot updates."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        logger = get_logger("storyfetch.presentation.bot")
        update = data.get("event_update")
        if update is not None:
            logger.debug(
                event=EventNames.BOT_UPDATE_RECEIVED,
                update_id=update.update_id,
            )
        return await handler(event, data)
