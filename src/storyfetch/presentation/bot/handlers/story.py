"""Story download handler — resolve @username and enqueue delivery."""

from __future__ import annotations

import re
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.types import Message

from storyfetch.modules.jobs.domain.job import JobQueue
from storyfetch.modules.target.application.contracts.resolver import ResolverError
from storyfetch.modules.target.application.contracts.types import ResolverInputType
from storyfetch.presentation.bot.channel_gate import ensure_channel_gate_access
from storyfetch.presentation.bot.handlers.login import LoginStates
from storyfetch.presentation.bot.telegram_user import telegram_user_snapshot

_STORY_LINK_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?t\.me/s/([a-zA-Z][a-zA-Z0-9_]{4,31})/(\d+)$",
    re.IGNORECASE,
)

_DOWNLOAD_INPUT_TYPES = frozenset(
    {
        ResolverInputType.USERNAME,
        ResolverInputType.PROFILE_LINK,
        ResolverInputType.STORY_LINK,
    }
)


def create_story_router() -> Router:
    router = Router(name="story")

    async def _enqueue_download(message: Message, services: Any, t: Any, raw_input: str) -> None:
        if message.from_user is None:
            return
        if not await ensure_channel_gate_access(message, services=services, t=t):
            return

        input_type = services.universal_resolver.detect_input_type(raw_input)
        if input_type not in _DOWNLOAD_INPUT_TYPES:
            await message.answer(t("story-usage"))
            return

        await services.user_bootstrap.ensure_user(
            telegram_user_snapshot(message.from_user),
        )

        try:
            await services.universal_resolver.resolve(raw_input)
        except ResolverError as exc:
            await message.answer(t("story-download-failed", reason=str(exc)))
            return

        payload: dict[str, object] = {
            "raw_input": raw_input,
            "chat_id": message.from_user.id,
        }
        story_match = _STORY_LINK_RE.match(raw_input)
        if story_match is not None:
            payload["story_id"] = int(story_match.group(2))

        await services.queue.enqueue(
            JobQueue.MEDIA_FREE,
            "user_download",
            payload,
        )
        await message.answer(t("story-download-started"))

    @router.message(Command("story"))
    async def cmd_story(message: Message, command: CommandObject, services: Any, t: Any) -> None:
        if not command.args or not command.args.strip():
            await message.answer(t("story-usage"))
            return
        await _enqueue_download(message, services, t, command.args.strip())

    @router.message(
        F.text,
        ~F.text.startswith("/"),
        ~StateFilter(LoginStates),
    )
    async def on_story_input(message: Message, services: Any, t: Any) -> None:
        if message.from_user is None or message.text is None:
            return

        raw_input = message.text.strip()
        await _enqueue_download(message, services, t, raw_input)

    return router
