"""Start command handler — H onboarding (auto locale + action screen)."""

from __future__ import annotations

import contextlib
from typing import Any

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from storyfetch.bot.account import build_account_markup, build_account_text
from storyfetch.bot.emojis.catalog import tg_emoji_html
from storyfetch.bot.handlers.language import LanguageSearchStates
from storyfetch.bot.handlers.login import begin_login
from storyfetch.bot.keyboards.common import (
    SETTINGS_ACCOUNT,
    SETTINGS_ACTIVITY,
    SETTINGS_BILLING,
    SETTINGS_DATA_MANAGEMENT,
    SETTINGS_DOWNLOADS,
    SETTINGS_LANGUAGE,
    SETTINGS_NOTIFICATIONS,
    SETTINGS_PLANS,
    SETTINGS_PREMIUM,
    SETTINGS_PRIVACY,
    SETTINGS_REFERRALS,
    SETTINGS_SERVICE_STATUS,
    SETTINGS_SUPPORT,
    SETTINGS_SUPPORT_FAQ,
    SETTINGS_SUPPORT_TELEGRAM,
    SETTINGS_SUPPORT_TICKET,
    SETTINGS_TIMEZONE,
    SETTINGS_USAGE,
    SETTINGS_WATCHES,
    START_BACK,
    START_HELP,
    START_LOGIN,
    START_SETTINGS,
    support_menu_keyboard,
)
from storyfetch.bot.onboarding import (
    build_language_picker_markup,
    build_language_picker_text,
    build_settings_markup,
    build_settings_text,
    build_start_keyboard,
    build_welcome_text,
)
from storyfetch.bot.telegram_user import telegram_user_snapshot
from storyfetch.core.container import Container
from storyfetch.i18n.telegram_locale import resolve_locale_from_telegram
from storyfetch.services.user_bootstrap import UserBootstrapService


class SupportTicketStates(StatesGroup):
    waiting_subject = State()
    waiting_details = State()


def create_start_router() -> Router:
    router = Router(name="start")

    @router.message(CommandStart())
    async def cmd_start(
        message: Message,
        command: CommandObject,
        services: Any,
        container: Container,
        t: Any,
        locale: str,
        state: FSMContext,
    ) -> None:
        if message.from_user is None:
            return

        user_service: UserBootstrapService = services.user_bootstrap
        existing = await user_service.get_by_telegram_user_id(message.from_user.id)
        await user_service.ensure_user(
            telegram_user_snapshot(message.from_user, start_payload=command.args),
            language=None if existing is not None else locale,
        )

        # A prior /start may have left a live, fully-interactive keyboard behind
        # (we always send a new message here, never edit the old one). Strip that
        # keyboard so the chat doesn't accumulate duplicate action menus.
        previous_data = await state.get_data()
        previous_message_id = previous_data.get("onboarding_message_id")
        if previous_message_id is not None and message.bot is not None:
            # Already edited/deleted, or too old to edit — safe to ignore.
            with contextlib.suppress(TelegramBadRequest):
                await message.bot.edit_message_reply_markup(
                    chat_id=message.chat.id,
                    message_id=previous_message_id,
                    reply_markup=None,
                )

        name = message.from_user.first_name or message.from_user.username or "User"
        is_returning = existing is not None
        sent = await message.answer(
            build_welcome_text(t, name=name, is_returning=is_returning),
            reply_markup=build_start_keyboard(t, container),
        )
        await state.update_data(onboarding_message_id=sent.message_id)

    @router.callback_query(F.data == START_LOGIN)
    async def on_start_login(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        state: FSMContext,
    ) -> None:
        if not isinstance(callback.message, Message) or callback.from_user is None:
            await callback.answer()
            return
        await callback.answer()
        await begin_login(
            callback.message,
            from_user=callback.from_user,
            services=services,
            t=t,
            state=state,
        )

    @router.callback_query(F.data == START_HELP)
    async def on_start_help(callback: CallbackQuery, t: Any) -> None:
        if callback.message is None:
            await callback.answer()
            return
        await callback.answer()
        await callback.message.answer(t("help-text"))

    @router.callback_query(F.data == START_SETTINGS)
    async def on_start_settings(callback: CallbackQuery, t: Any, state: FSMContext) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        await state.clear()
        await callback.message.edit_text(
            build_settings_text(t),
            reply_markup=build_settings_markup(t),
        )

    @router.callback_query(F.data == SETTINGS_LANGUAGE)
    async def on_settings_language(
        callback: CallbackQuery,
        t: Any,
        services: Any,
        state: FSMContext,
    ) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()

        current_locale = None
        if callback.from_user is not None:
            # Fallback: Telegram language_code orqali locale ni aniqlab olish.
            # DB user yo‘q bo‘lish ehtimoli yoki DI `services` kechikishi bo‘lsa ham UX buzilmaydi.
            current_locale = resolve_locale_from_telegram(callback.from_user.language_code)
            existing = await services.user_bootstrap.get_by_telegram_user_id(callback.from_user.id)
            if existing is not None:
                current_locale = existing.language
        await callback.message.edit_text(
            build_language_picker_text(t, current_locale=current_locale),
            reply_markup=build_language_picker_markup(
                t,
                from_settings=True,
                current_locale=current_locale,
            ),
        )
        await state.set_state(LanguageSearchStates.waiting_query)

    @router.callback_query(F.data == SETTINGS_ACCOUNT)
    async def on_settings_account(
        callback: CallbackQuery,
        services: Any,
        t: Any,
        locale: str,
    ) -> None:
        if callback.from_user is None or not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        try:
            summary = await services.account.build_summary(
                telegram_user_id=callback.from_user.id,
                bot=callback.message.bot,
            )
        except LookupError:
            return
        await callback.message.edit_text(
            build_account_text(t, summary, locale=locale),
            reply_markup=build_account_markup(t),
        )

    @router.callback_query(
        F.data.in_(
            {
                SETTINGS_DOWNLOADS,
                SETTINGS_BILLING,
                SETTINGS_REFERRALS,
                SETTINGS_USAGE,
                SETTINGS_PRIVACY,
                SETTINGS_TIMEZONE,
                SETTINGS_SERVICE_STATUS,
                SETTINGS_PLANS,
                SETTINGS_ACTIVITY,
                SETTINGS_DATA_MANAGEMENT,
                SETTINGS_WATCHES,
                SETTINGS_PREMIUM,
                SETTINGS_NOTIFICATIONS,
            }
        )
    )
    async def on_settings_stub(callback: CallbackQuery, t: Any) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        key_map = {
            SETTINGS_WATCHES: "settings-watches-text",
            SETTINGS_PREMIUM: "settings-premium-text",
            SETTINGS_NOTIFICATIONS: "settings-notifications-text",
            SETTINGS_DOWNLOADS: "settings-downloads-text",
            SETTINGS_BILLING: "settings-billing-text",
            SETTINGS_REFERRALS: "settings-referrals-text",
            SETTINGS_USAGE: "settings-usage-text",
            SETTINGS_PRIVACY: "settings-privacy-text",
            SETTINGS_TIMEZONE: "settings-timezone-text",
            SETTINGS_SERVICE_STATUS: "settings-service-status-text",
            SETTINGS_PLANS: "settings-plans-text",
            SETTINGS_ACTIVITY: "settings-activity-text",
            SETTINGS_DATA_MANAGEMENT: "settings-data-management-text",
        }
        icon_key_map = {
            SETTINGS_WATCHES: "watch",
            SETTINGS_PREMIUM: "premium",
            SETTINGS_NOTIFICATIONS: "notifications",
            SETTINGS_DOWNLOADS: "downloads",
            SETTINGS_BILLING: "billing",
            SETTINGS_REFERRALS: "referrals",
            SETTINGS_USAGE: "usage",
            SETTINGS_PRIVACY: "privacy",
            SETTINGS_TIMEZONE: "timezone",
            SETTINGS_SERVICE_STATUS: "service_status",
            SETTINGS_PLANS: "plans",
            SETTINGS_ACTIVITY: "activity",
            SETTINGS_DATA_MANAGEMENT: "data",
        }
        await callback.answer()
        await callback.message.edit_text(
            f"{tg_emoji_html(icon_key_map[callback.data])} "
            f"{t(key_map.get(callback.data or '', 'settings-title'))}"
            if callback.data in icon_key_map
            else t(key_map.get(callback.data or "", "settings-title")),
            reply_markup=build_settings_markup(t),
        )

    @router.callback_query(F.data == SETTINGS_SUPPORT)
    async def on_settings_support(callback: CallbackQuery, t: Any) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        await callback.message.edit_text(
            f"{tg_emoji_html('help')} {t('support-title')}",
            reply_markup=support_menu_keyboard(
                faq_label=t("button-support-faq"),
                telegram_label=t("button-support-telegram"),
                ticket_label=t("button-support-ticket"),
                back_callback=START_SETTINGS,
                back_label=t("button-back"),
            ),
        )

    @router.callback_query(F.data == SETTINGS_SUPPORT_FAQ)
    async def on_settings_support_faq(callback: CallbackQuery, t: Any) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        await callback.message.edit_text(
            t("help-text"),
            reply_markup=support_menu_keyboard(
                faq_label=t("button-support-faq"),
                telegram_label=t("button-support-telegram"),
                ticket_label=t("button-support-ticket"),
                back_callback=START_SETTINGS,
                back_label=t("button-back"),
            ),
        )

    @router.callback_query(F.data == SETTINGS_SUPPORT_TELEGRAM)
    async def on_settings_support_telegram(
        callback: CallbackQuery,
        t: Any,
        container: Container,
    ) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()

        support_ids: list[int] = []
        admin = getattr(container.settings, "admin", None)
        if admin is not None and hasattr(admin, "support_admin_ids"):
            support_ids = list(admin.support_admin_ids or [])
        if not support_ids and admin is not None and hasattr(admin, "admin_ids"):
            support_ids = list(admin.admin_ids or [])

        admins_html = (
            "\n".join(f'• <a href="tg://user?id={aid}">Admin #{aid}</a>' for aid in support_ids)
            if support_ids
            else t("support-telegram-no-admins")
        )

        await callback.message.edit_text(
            t("support-telegram-text", admins=admins_html),
            reply_markup=support_menu_keyboard(
                faq_label=t("button-support-faq"),
                telegram_label=t("button-support-telegram"),
                ticket_label=t("button-support-ticket"),
                back_callback=START_SETTINGS,
                back_label=t("button-back"),
            ),
        )

    @router.callback_query(F.data == SETTINGS_SUPPORT_TICKET)
    async def on_settings_support_ticket(
        callback: CallbackQuery,
        t: Any,
        state: FSMContext,
    ) -> None:
        if not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        await state.set_state(SupportTicketStates.waiting_subject)
        await callback.message.edit_text(t("support-ticket-subject-prompt"))
        # Next user message will be captured by FSM handlers below.

    @router.message(StateFilter(SupportTicketStates.waiting_subject), F.text)
    async def on_ticket_subject(message: Message, t: Any, state: FSMContext) -> None:
        if not message.from_user:
            return
        await state.update_data(subject=(message.text or "").strip())
        await state.set_state(SupportTicketStates.waiting_details)
        await message.answer(t("support-ticket-details-prompt"))

    @router.message(StateFilter(SupportTicketStates.waiting_details), F.text)
    async def on_ticket_details(
        message: Message,
        t: Any,
        state: FSMContext,
        container: Container,
    ) -> None:
        data = await state.get_data()
        subject = (data.get("subject") or "").strip()
        details = (message.text or "").strip()
        await state.clear()

        support_ids: list[int] = []
        admin = getattr(container.settings, "admin", None)
        if admin is not None and hasattr(admin, "support_admin_ids"):
            support_ids = list(admin.support_admin_ids or [])
        if not support_ids and admin is not None and hasattr(admin, "admin_ids"):
            support_ids = list(admin.admin_ids or [])

        sender_id = message.from_user.id if message.from_user else None
        sender_name = message.from_user.full_name if message.from_user else ""
        sender_username = (
            f"@{message.from_user.username}"
            if message.from_user and message.from_user.username
            else ""
        )

        if support_ids:
            if message.bot is None:
                msg = "incoming message without bot"
                raise RuntimeError(msg)
            for aid in support_ids:
                await message.bot.send_message(
                    aid,
                    "\n".join(
                        [
                            "📝 Support ticket",
                            f"From: {sender_name} {sender_username}".strip(),
                            f"Telegram user id: {sender_id}" if sender_id is not None else "",
                            "",
                            f"Subject: {subject}",
                            f"Details: {details}",
                        ]
                    ),
                )

        await message.answer(t("support-ticket-sent-confirm"))
        await message.answer(
            t("support-title"),
            reply_markup=support_menu_keyboard(
                faq_label=t("button-support-faq"),
                telegram_label=t("button-support-telegram"),
                ticket_label=t("button-support-ticket"),
                back_callback=START_SETTINGS,
                back_label=t("button-back"),
            ),
        )

    @router.callback_query(F.data == START_BACK)
    async def on_start_back(
        callback: CallbackQuery,
        container: Container,
        services: Any,
        t: Any,
        state: FSMContext,
    ) -> None:
        if callback.from_user is None or not isinstance(callback.message, Message):
            await callback.answer()
            return
        await callback.answer()
        await state.clear()
        name = callback.from_user.first_name or callback.from_user.username or "User"
        existing = await services.user_bootstrap.get_by_telegram_user_id(callback.from_user.id)
        await callback.message.edit_text(
            build_welcome_text(t, name=name, is_returning=existing is not None),
            reply_markup=build_start_keyboard(t, container),
        )

    return router
