"""Telegram user id resolver — numeric IDs (STORY-36)."""

from __future__ import annotations

import re

from storyfetch.contracts.resolvers.resolver import ResolverContext, ResolverError
from storyfetch.contracts.resolvers.types import ResolvedTarget, ResolverInputType
from storyfetch.resolvers.identity_mapper import map_identity

_USER_ID_RE = re.compile(r"^(?:tg://user\?id=)?(\d+)$")


class TelegramUserIdResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.TELEGRAM_USER_ID

    def can_resolve(self, raw_input: str) -> bool:
        return _USER_ID_RE.match(raw_input.strip()) is not None

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        del context
        match = _USER_ID_RE.match(raw_input.strip())
        if match is None:
            msg = f"Invalid telegram user id: {raw_input!r}"
            raise ResolverError(msg)
        return map_identity(telegram_user_id=int(match.group(1)))
