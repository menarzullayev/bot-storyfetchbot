"""Profile link resolver — t.me/username URLs (STORY-33)."""

from __future__ import annotations

import re

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.identity_mapper import map_lookup_result

_PROFILE_LINK_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?t\.me/([a-zA-Z][a-zA-Z0-9_]{4,31})/?$",
    re.IGNORECASE,
)
_RESERVED = frozenset({"s", "joinchat", "addstickers", "share", "proxy", "socks"})


class ProfileLinkResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.PROFILE_LINK

    def can_resolve(self, raw_input: str) -> bool:
        match = _PROFILE_LINK_RE.match(raw_input.strip())
        if match is None:
            return False
        return match.group(1).lower() not in _RESERVED

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        match = _PROFILE_LINK_RE.match(raw_input.strip())
        if match is None:
            msg = f"Invalid profile link: {raw_input!r}"
            raise ResolverError(msg)
        username = match.group(1)
        if username.lower() in _RESERVED:
            msg = f"Reserved Telegram path: {username}"
            raise ResolverError(msg)
        if context.lookup_username is None:
            msg = "Profile link requires username lookup"
            raise ResolverError(msg)
        result = await context.lookup_username(username)
        return map_lookup_result(result)
