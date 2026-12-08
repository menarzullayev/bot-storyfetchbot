"""Story link resolver — t.me/s/... story URLs (STORY-32)."""

from __future__ import annotations

import re

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.identity_mapper import map_lookup_result

_STORY_LINK_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?t\.me/s/([a-zA-Z][a-zA-Z0-9_]{4,31})/(\d+)$",
    re.IGNORECASE,
)


class StoryLinkResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.STORY_LINK

    def can_resolve(self, raw_input: str) -> bool:
        return _STORY_LINK_RE.match(raw_input.strip()) is not None

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        match = _STORY_LINK_RE.match(raw_input.strip())
        if match is None:
            msg = f"Invalid story link: {raw_input!r}"
            raise ResolverError(msg)
        username = match.group(1)
        if context.lookup_username is None:
            msg = "Story link requires username lookup"
            raise ResolverError(msg)
        result = await context.lookup_username(username)
        return map_lookup_result(result)
