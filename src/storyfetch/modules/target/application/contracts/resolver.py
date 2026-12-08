"""Resolver contract — input → canonical identity (STORY-30, ADR-008)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Protocol

from storyfetch.modules.target.application.contracts.types import (
    ResolvedTarget,
    ResolverInputType,
    UsernameLookupResult,
)


class ResolverError(ValueError):
    """Raised when input cannot be resolved."""


UsernameLookup = Callable[[str], Awaitable[UsernameLookupResult]]


@dataclass(slots=True)
class ResolverContext:
    """Optional runtime dependencies for resolvers that need Telegram lookup."""

    lookup_username: UsernameLookup | None = field(default=None)


class Resolver(Protocol):
    """Maps a raw user input string to canonical identity."""

    @property
    def input_type(self) -> ResolverInputType: ...

    def can_resolve(self, raw_input: str) -> bool: ...

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget: ...
