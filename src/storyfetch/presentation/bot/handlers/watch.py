"""Watch command handlers — /watch and /watched."""

from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from storyfetch.modules.target.application.contracts.resolver import ResolverError
from storyfetch.modules.target.application.contracts.types import ResolverInputType
from storyfetch.presentation.bot.channel_gate import ensure_channel_gate_access
from storyfetch.presentation.bot.keyboards.common import (
    PROGRESSIVE_PREMIUM,
    PROGRESSIVE_WATCH_PREFIX,
    START_WATCH,
)
from storyfetch.presentation.bot.telegram_user import telegram_user_snapshot


def _format_target_label(username: str | None, telegram_user_id: int | None) -> str:
    if username:
        return f"@{username.lstrip('@')}"
    if telegram_user_id is not None:
        return str(telegram_user_id)
    return "?"


async def _resolve_watch_target(services: Any, raw: str) -> Any:
    input_type = services.universal_resolver.detect_input_type(raw)
    if input_type not in {ResolverInputType.USERNAME, ResolverInputType.PROFILE_LINK}:
        msg = "unsupported_input"
        raise ResolverError(msg)
    return await services.universal_resolver.resolve(raw)


async def _start_watch_for_user(
    message: Message,
    *,
    services: Any,
    t: Any,
    raw_target: str,
) -> None:
    if message.from_user is None:
        return
    if not await ensure_channel_gate_access(message, services=services, t=t):
        return

    user = await services.user_bootstrap.ensure_user(
        telegram_user_snapshot(message.from_user),
    )
    if user.id is None:
        await message.answer(t("watch-failed", reason="user_not_persisted"))
        return

    try:
        resolved = await _resolve_watch_target(services, raw_target.strip())
        target = await services.watch.register_target(resolved)
        if target.id is None:
            await message.answer(t("watch-failed", reason="target_not_persisted"))
            return
        await services.watch.create_watch(user.id, target.id)
    except ResolverError as exc:
        await message.answer(t("watch-failed", reason=str(exc)))
        return

    label = _format_target_label(resolved.username, resolved.telegram_user_id)
    await message.answer(t("watch-started", target=label))


async def _list_watched(message: Message, *, services: Any, t: Any) -> None:
    if message.from_user is None:
        return

    user = await services.user_bootstrap.get_by_telegram_user_id(message.from_user.id)
    if user is None or user.id is None:
        await message.answer(t("watched-empty"))
        return

    labels = await services.watch.list_active_watch_labels(user.id)
    if not labels:
        await message.answer(t("watched-empty"))
        return

    await message.answer(t("watched-list", list="\n".join(f"• {label}" for label in labels)))


def create_watch_router() -> Router:
    router = Router(name="watch")

    @router.message(Command("watch"))
    async def cmd_watch(message: Message, command: CommandObject, services: Any, t: Any) -> None:
        if not command.args or not command.args.strip():
            await message.answer(t("watch-usage"))
            return
        await _start_watch_for_user(
            message, services=services, t=t, raw_target=command.args.strip()
        )

    @router.message(Command("watched"))
    async def cmd_watched(message: Message, services: Any, t: Any) -> None:
        await _list_watched(message, services=services, t=t)

    @router.callback_query(F.data == START_WATCH)
    async def on_start_watch(callback: CallbackQuery, t: Any) -> None:
        if callback.message is None:
            await callback.answer()
            return
        await callback.answer()
        await callback.message.answer(t("watch-hint"))

    @router.callback_query(F.data.startswith(PROGRESSIVE_WATCH_PREFIX))
    async def on_progressive_watch(callback: CallbackQuery, services: Any, t: Any) -> None:
        if not isinstance(callback.message, Message) or callback.data is None:
            await callback.answer()
            return
        await callback.answer()
        username = callback.data.removeprefix(PROGRESSIVE_WATCH_PREFIX)
        await _start_watch_for_user(
            callback.message,
            services=services,
            t=t,
            raw_target=f"@{username}",
        )

    @router.callback_query(F.data == PROGRESSIVE_PREMIUM)
    async def on_progressive_premium(callback: CallbackQuery, t: Any) -> None:
        if callback.message is None:
            await callback.answer()
            return
        await callback.answer()
        await callback.message.answer(t("premium-cta-text"))

    return router
