"""Locale resolution — Update vs Message, DB sync."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from aiogram.types import Chat, Message, Update, User

from storyfetch.presentation.bot.middlewares.container import resolve_user_locale
from storyfetch.shared.config.models import I18nSettings, LocaleCode
from storyfetch.shared.i18n.telegram_locale import (
    extract_telegram_identity,
    resolve_locale_from_telegram,
)


def _user(*, uid: int = 1, language_code: str | None = "en") -> User:
    return User(
        id=uid,
        is_bot=False,
        first_name="Test",
        language_code=language_code,
    )


def _chat(uid: int = 42) -> Chat:
    return Chat(id=uid, type="private")


def test_extract_telegram_identity_from_update_message() -> None:
    tg_user = _user(uid=42, language_code="en-US")
    update = Update(
        update_id=1,
        message=Message(message_id=1, date=cast(Any, 0), chat=_chat(42), from_user=tg_user),
    )
    uid, code = extract_telegram_identity(update, {})
    assert uid == 42
    assert code == "en-US"


def test_extract_telegram_identity_prefers_event_from_user() -> None:
    update = Update(update_id=1)
    ctx_user = _user(uid=99, language_code="ru")
    uid, code = extract_telegram_identity(update, {"event_from_user": ctx_user})
    assert uid == 99
    assert code == "ru"


@pytest.mark.asyncio
async def test_resolve_user_locale_new_user_uses_telegram_language_not_default() -> None:
    tg_user = _user(uid=2013802500, language_code="en")
    update = Update(
        update_id=1,
        message=Message(message_id=1, date=cast(Any, 0), chat=_chat(2013802500), from_user=tg_user),
    )
    container = SimpleNamespace(
        settings=SimpleNamespace(i18n=I18nSettings.model_construct(default_locale="uz")),
        services=SimpleNamespace(
            user_bootstrap=SimpleNamespace(get_by_telegram_user_id=AsyncMock(return_value=None)),
        ),
    )
    locale: LocaleCode = await resolve_user_locale(update, container, {"event_from_user": tg_user})  # type: ignore[arg-type]
    assert locale == "en"


@pytest.mark.asyncio
async def test_resolve_user_locale_existing_user_uses_db_language() -> None:
    tg_user = _user(uid=1, language_code="en")
    update = Update(update_id=1)
    db_user = SimpleNamespace(language="ru")
    container = SimpleNamespace(
        settings=SimpleNamespace(i18n=I18nSettings.model_construct(default_locale="uz")),
        services=SimpleNamespace(
            user_bootstrap=SimpleNamespace(get_by_telegram_user_id=AsyncMock(return_value=db_user)),
        ),
    )
    locale = await resolve_user_locale(update, container, {"event_from_user": tg_user})  # type: ignore[arg-type]
    assert locale == "ru"


def test_resolve_locale_from_telegram_unknown_falls_back_uz() -> None:
    assert resolve_locale_from_telegram("de") == "uz"
