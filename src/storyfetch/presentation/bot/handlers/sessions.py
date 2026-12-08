"""Sessions section handlers — Settings → Sessions (list / detail / remove / reconnect / add)."""

from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from storyfetch.presentation.bot.handlers.login import begin_login
from storyfetch.presentation.bot.keyboards.common import (
    SESSION_ADD,
    SESSION_DELETE_PREFIX,
    SESSION_RECONNECT_PREFIX,
    SESSION_REMOVE_PREFIX,
    SESSION_VIEW_PREFIX,
    SESSIONS_LIST,
    SETTINGS_SESSIONS,
    parse_session_id,
)
from storyfetch.presentation.bot.sessions_screen import (
    build_session_detail_markup,
    build_session_detail_text,
    build_session_remove_confirm_markup,
    build_session_remove_confirm_text,
    build_sessions_list_markup,
    build_sessions_list_text,
)


def create_sessions_router() -> Router:
    router = Router(name="sessions")

    async def _render_list(callback: CallbackQuery, services: Any, t: Any) -> None:
        if callback.from_user is None or not isinstance(callback.message, Message):
            return
        items = await services.sessions_screen.list_for_user(
            telegram_user_id=callback.from_user.id,
        )
        await callback.message.edit_text(
            build_sessions_list_text(t, items),
            reply_markup=build_sessions_list_markup(t, items),
        )

    async def _start_login_flow(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        state: FSMContext,
        *,
        prompt_key: str,
    ) -> None:
        if not isinstance(callback.message, Message):
            return
        await callback.message.answer(t(prompt_key))
        await begin_login(
            callback.message,
            from_user=callback.from_user,
            services=services,
            t=t,
            state=state,
        )

    @router.callback_query(F.data == SETTINGS_SESSIONS)
    async def on_open_sessions(callback: CallbackQuery, services: Any, t: Any) -> None:
        await callback.answer()
        await _render_list(callback, services, t)

    @router.callback_query(F.data == SESSIONS_LIST)
    async def on_back_to_sessions_list(callback: CallbackQuery, services: Any, t: Any) -> None:
        await callback.answer()
        await _render_list(callback, services, t)

    @router.callback_query(F.data.startswith(SESSION_VIEW_PREFIX))
    async def on_view_session(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        locale: str,
    ) -> None:
        if (
            callback.from_user is None
            or not isinstance(callback.message, Message)
            or callback.data is None
        ):
            await callback.answer()
            return
        await callback.answer()
        session_id = parse_session_id(callback.data, SESSION_VIEW_PREFIX)
        if session_id is None:
            await callback.message.edit_text(t("callback-stale-toast"))
            return
        detail = await services.sessions_screen.get_detail(
            telegram_user_id=callback.from_user.id,
            session_id=session_id,
        )
        if detail is None:
            await callback.message.edit_text(t("session-not-found"))
            return
        await callback.message.edit_text(
            build_session_detail_text(t, detail, locale),
            reply_markup=build_session_detail_markup(
                t, session_id=session_id, status=detail.status
            ),
        )

    @router.callback_query(F.data.startswith(SESSION_REMOVE_PREFIX))
    async def on_request_session_removal(callback: CallbackQuery, t: Any) -> None:
        if not isinstance(callback.message, Message) or callback.data is None:
            await callback.answer()
            return
        await callback.answer()
        session_id = parse_session_id(callback.data, SESSION_REMOVE_PREFIX)
        if session_id is None:
            await callback.message.edit_text(t("callback-stale-toast"))
            return
        await callback.message.edit_text(
            build_session_remove_confirm_text(t, session_id),
            reply_markup=build_session_remove_confirm_markup(t, session_id),
        )

    @router.callback_query(F.data.startswith(SESSION_DELETE_PREFIX))
    async def on_confirm_session_removal(callback: CallbackQuery, services: Any, t: Any) -> None:
        if (
            callback.from_user is None
            or not isinstance(callback.message, Message)
            or callback.data is None
        ):
            await callback.answer()
            return
        await callback.answer()
        session_id = parse_session_id(callback.data, SESSION_DELETE_PREFIX)
        if session_id is None:
            await callback.message.edit_text(t("callback-stale-toast"))
            return
        removed = await services.sessions_screen.remove(
            telegram_user_id=callback.from_user.id,
            session_id=session_id,
        )
        await callback.message.answer(
            t("session-remove-success" if removed else "session-remove-failed")
        )
        await _render_list(callback, services, t)

    @router.callback_query(F.data.startswith(SESSION_RECONNECT_PREFIX))
    async def on_reconnect_session(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        state: FSMContext,
    ) -> None:
        await callback.answer()
        await _start_login_flow(callback, services, t, state, prompt_key="session-reconnect-prompt")

    @router.callback_query(F.data == SESSION_ADD)
    async def on_add_session(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        state: FSMContext,
    ) -> None:
        await callback.answer()
        await _start_login_flow(callback, services, t, state, prompt_key="session-add-prompt")

    return router
