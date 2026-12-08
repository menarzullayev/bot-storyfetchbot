"""Login flow handlers — contact, code, 2FA.

Telegram Bot API constraint: a contact-share button only exists on a
ReplyKeyboardMarkup (bottom keyboard), and editMessageText cannot attach or
remove a ReplyKeyboardMarkup — only a newly *sent* message can. So the phone
request (which needs that keyboard) is necessarily a separate message; every
step after the contact is received (code, 2FA, success/failure) edits that
one "wizard" message in place instead of sending new ones.
"""

from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from aiogram.types import User as TelegramUser

from storyfetch.modules.account.application.login import LoginFailedResult, LoginService, LoginStep
from storyfetch.presentation.bot.filters.contact import ContactFilter
from storyfetch.presentation.bot.keyboards.common import contact_keyboard, remove_keyboard
from storyfetch.presentation.bot.telegram_user import telegram_user_snapshot


class LoginStates(StatesGroup):
    waiting_contact = State()
    waiting_code = State()
    waiting_password = State()


async def _edit_wizard_message(message: Message, state: FSMContext, text: str) -> None:
    """Edit the tracked wizard message in place; fall back to a new message
    if it's gone (edited/deleted/too old) so the user is never left silent."""
    data = await state.get_data()
    wizard_message_id = data.get("wizard_message_id")
    if wizard_message_id is not None and message.bot is not None:
        try:
            await message.bot.edit_message_text(
                text,
                chat_id=message.chat.id,
                message_id=wizard_message_id,
            )
            return
        except TelegramBadRequest:
            pass
    await message.answer(text)


async def begin_login(
    message: Message,
    *,
    from_user: TelegramUser | None,
    services: Any,
    t: Any,
    state: FSMContext,
) -> None:
    """Shared login entry — /login command, start:login, sessions Add/Reconnect.

    ``from_user`` is the person to log in — pass ``message.from_user`` when
    ``message`` is a user-sent message (e.g. /login), or ``callback.from_user``
    when ``message`` is ``callback.message`` (a bot-sent message being edited,
    whose own ``.from_user`` would be the bot itself, not the clicking user).
    """
    if from_user is None:
        return

    login_service: LoginService = services.login
    user = await services.user_bootstrap.ensure_user(
        telegram_user_snapshot(from_user),
    )
    if user.id is None:
        await message.answer(t("login-failed", reason="user_not_persisted"))
        return

    result = await login_service.start_login(
        user_id=user.id,
        telegram_user_id=user.telegram_user_id,
    )
    if result.message_key == "login-already-active":
        await message.answer(t(result.message_key))
        return

    await state.clear()
    await state.set_state(LoginStates.waiting_contact)
    await message.answer(
        t(result.message_key),
        reply_markup=contact_keyboard(t("button-share-contact")),
    )


def create_login_router() -> Router:
    router = Router(name="login")

    @router.message(Command("login"))
    async def cmd_login(message: Message, services: Any, t: Any, state: FSMContext) -> None:
        await begin_login(message, from_user=message.from_user, services=services, t=t, state=state)

    @router.message(StateFilter(LoginStates.waiting_contact), ContactFilter())
    async def on_contact_shared(message: Message, services: Any, t: Any, state: FSMContext) -> None:
        if message.from_user is None or message.contact is None:
            return

        user = await services.user_bootstrap.get_by_telegram_user_id(message.from_user.id)
        if user is None or user.id is None:
            await message.answer(t("login-failed", reason="user_not_found"))
            return

        phone = message.contact.phone_number
        if not phone.startswith("+"):
            phone = f"+{phone}"

        result = await services.login.submit_phone(
            user_id=user.id,
            telegram_user_id=user.telegram_user_id,
            phone_number=phone,
        )
        if isinstance(result, LoginFailedResult):
            await state.clear()
            await message.answer(
                t(result.message_key, reason=result.reason),
                reply_markup=remove_keyboard(),
            )
            return

        # This message becomes the wizard anchor — every step from here on
        # edits it instead of sending a new bubble (ADR: login wizard UX).
        sent = await message.answer(
            t(result.message_key, phone=phone),
            reply_markup=remove_keyboard(),
        )
        await state.set_state(LoginStates.waiting_code)
        await state.update_data(wizard_message_id=sent.message_id)

    @router.message(StateFilter(LoginStates.waiting_contact))
    async def on_contact_required(message: Message, t: Any) -> None:
        await message.answer(t("contact-required"))

    @router.message(StateFilter(LoginStates.waiting_code), F.text)
    async def on_code_submitted(message: Message, services: Any, t: Any, state: FSMContext) -> None:
        if message.from_user is None or message.text is None:
            return

        result = await services.login.submit_code(
            telegram_user_id=message.from_user.id,
            code=message.text.strip(),
        )
        if isinstance(result, LoginFailedResult):
            if result.step == LoginStep.NEED_PASSWORD:
                await state.set_state(LoginStates.waiting_password)
                await _edit_wizard_message(message, state, t(result.message_key))
                return
            if result.step == LoginStep.NEED_PHONE:
                # Code expired / pending login lost — same anchor message
                # tells the user to restart; no point retrying this code.
                await state.clear()
                await _edit_wizard_message(message, state, t(result.message_key))
                return
            await _edit_wizard_message(message, state, t(result.message_key, reason=result.reason))
            return

        await state.clear()
        await _edit_wizard_message(message, state, t(result.message_key))

    @router.message(StateFilter(LoginStates.waiting_password), F.text)
    async def on_password_submitted(
        message: Message,
        services: Any,
        t: Any,
        state: FSMContext,
    ) -> None:
        if message.from_user is None or message.text is None:
            return

        result = await services.login.submit_password(
            telegram_user_id=message.from_user.id,
            password=message.text.strip(),
        )
        if isinstance(result, LoginFailedResult):
            await _edit_wizard_message(message, state, t(result.message_key, reason=result.reason))
            return

        await state.clear()
        await _edit_wizard_message(message, state, t(result.message_key))

    return router
