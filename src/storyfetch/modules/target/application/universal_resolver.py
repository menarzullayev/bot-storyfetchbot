"""Universal resolver service + registry (STORY-30..37)."""

from __future__ import annotations

from storyfetch.modules.target.application.contracts.resolver import (
    Resolver,
    ResolverContext,
    ResolverError,
    UsernameLookup,
)
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.contact import ContactResolver
from storyfetch.modules.target.application.resolvers.profile_link import ProfileLinkResolver
from storyfetch.modules.target.application.resolvers.story_link import StoryLinkResolver
from storyfetch.modules.target.application.resolvers.telegram_user_id import TelegramUserIdResolver
from storyfetch.modules.target.application.resolvers.user_share import UserShareResolver
from storyfetch.modules.target.application.resolvers.username import UsernameResolver


class UniversalResolverService:
    """Detects input type and delegates to the registered resolver."""

    def __init__(
        self,
        resolvers: list[Resolver] | None = None,
        *,
        lookup_username: UsernameLookup | None = None,
    ) -> None:
        self._lookup_username = lookup_username
        self._resolvers: list[Resolver] = resolvers or [
            StoryLinkResolver(),
            ProfileLinkResolver(),
            ContactResolver(),
            UserShareResolver(),
            UsernameResolver(),
            TelegramUserIdResolver(),
        ]

    def detect_input_type(self, raw_input: str) -> ResolverInputType | None:
        for resolver in self._resolvers:
            if resolver.can_resolve(raw_input):
                return resolver.input_type
        return None

    async def resolve(
        self,
        raw_input: str,
        context: ResolverContext | None = None,
    ) -> ResolvedTarget:
        ctx = context or ResolverContext(lookup_username=self._lookup_username)
        if ctx.lookup_username is None and self._lookup_username is not None:
            ctx = ResolverContext(lookup_username=self._lookup_username)
        for resolver in self._resolvers:
            if resolver.can_resolve(raw_input):
                return await resolver.resolve(raw_input, ctx)
        msg = f"Cannot resolve input: {raw_input!r}"
        raise ResolverError(msg)
