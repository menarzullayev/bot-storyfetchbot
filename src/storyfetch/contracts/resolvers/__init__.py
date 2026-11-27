"""Resolver contracts."""

from storyfetch.contracts.resolvers.resolver import Resolver, ResolverContext, ResolverError
from storyfetch.contracts.resolvers.types import ResolvedTarget, ResolverInputType

__all__ = [
    "ResolvedTarget",
    "Resolver",
    "ResolverContext",
    "ResolverError",
    "ResolverInputType",
]
