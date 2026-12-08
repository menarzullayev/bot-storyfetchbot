"""Language selection handlers — ADR-039 message edit flow."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from storyfetch.bot.keyboards.common import START_SETTINGS, language_keyboard_with_back
from storyfetch.bot.onboarding import (
    build_language_picker_markup,
    build_language_picker_text,
    build_start_keyboard,
    build_welcome_text,
)
from storyfetch.config.models import LocaleCode
from storyfetch.core.container import Container
from storyfetch.i18n.loader import I18n, available_locales


class LanguageSearchStates(StatesGroup):
    waiting_query = State()


def create_language_router() -> Router:
    router = Router(name="language")

    def _normalize(s: str) -> str:
        return " ".join((s or "").strip().lower().split())

    def _resolve_label(t: Any, locale: LocaleCode) -> str:
        try:
            return str(t("language-native-name", locale=locale))
        except Exception:  # noqa: S110 - fall through to the next label key
            pass
        try:
            return str(t(f"button-language-{locale}", locale=locale))
        except Exception:
            return str(locale)

    def _score(query: str, text: str) -> float:
        q = _normalize(query)
        t_norm = _normalize(text)
        if not q:
            return 0.0
        if q in t_norm:
            return 1.0
        return SequenceMatcher(None, q, t_norm).ratio()

    def _top_matches(
        query: str,
        t: Any,
        current_locale: LocaleCode | None,
        limit: int = 10,
    ) -> list[LocaleCode]:
        locales = list(available_locales())
        labels = {loc: _resolve_label(t, loc) for loc in locales}
        # Current locale should float to top on empty query
        if not _normalize(query) and current_locale in labels:
            locales_sorted = [current_locale] + [loc for loc in locales if loc != current_locale]
            return locales_sorted[:limit]
        scored = [(loc, _score(query, labels[loc])) for loc in locales]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [loc for loc, _ in scored[:limit]]

    @router.message(Command("language"))
    async def cmd_language(message: Message, t: Any) -> None:
        await message.answer(
            build_language_picker_text(t),
            reply_markup=build_language_picker_markup(t),
        )

    @router.callback_query(F.data.startswith("lang:"))
    async def on_language_selected(
        callback: CallbackQuery,
        services: Any,
        container: Container,
        i18n: I18n,
        state: FSMContext,
    ) -> None:
        if callback.from_user is None or callback.data is None:
            return
        if not isinstance(callback.message, Message):
            await callback.answer()
            return

        locale: LocaleCode = callback.data.split(":", maxsplit=1)[1]  # type: ignore[assignment]
        if locale not in available_locales():
            await callback.answer()
            return

        await services.user_bootstrap.set_language(
            telegram_user_id=callback.from_user.id,
            language=locale,
        )

        def t(key, **kwargs):
            return i18n.t(key, locale=locale, **kwargs)

        await callback.answer(t("language-set-toast"))

        name = callback.from_user.first_name or callback.from_user.username or "User"
        existing = await services.user_bootstrap.get_by_telegram_user_id(callback.from_user.id)
        await callback.message.edit_text(
            build_welcome_text(t, name=name, is_returning=existing is not None),
            reply_markup=build_start_keyboard(t, container),
        )
        await state.clear()

    @router.message(StateFilter(LanguageSearchStates.waiting_query), F.text)
    async def on_language_query(
        message: Message,
        t: Any,
        state: FSMContext,
        services: Any,
    ) -> None:
        if not message.from_user:
            return
        existing = await services.user_bootstrap.get_by_telegram_user_id(message.from_user.id)
        current_locale = existing.language if existing is not None else None

        locales = _top_matches(message.text or "", t, current_locale=current_locale)
        labels = {loc: _resolve_label(t, loc) for loc in locales}
        await message.answer(
            build_language_picker_text(t, current_locale=current_locale),
            reply_markup=language_keyboard_with_back(
                labels=labels,
                current_locale=current_locale,
                back_callback=START_SETTINGS,
                back_label=t("button-back"),
            ),
        )

    return router
