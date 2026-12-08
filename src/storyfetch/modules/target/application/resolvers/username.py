"""Username resolver — @username inputs (STORY-31)."""

from __future__ import annotations

import re

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.identity_mapper import map_lookup_result

_USERNAME_RE = re.compile(r"^@?([a-zA-Z][a-zA-Z0-9_]{4,31})$")


class UsernameResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.USERNAME

    def can_resolve(self, raw_input: str) -> bool:
        return _USERNAME_RE.match(raw_input.strip()) is not None

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        match = _USERNAME_RE.match(raw_input.strip())
        if match is None:
            msg = f"Invalid username input: {raw_input!r}"
            raise ResolverError(msg)
        username = match.group(1)
        if context.lookup_username is None:
            msg = "Username lookup is not available"
            raise ResolverError(msg)
        result = await context.lookup_username(username)
        return map_lookup_result(result)
