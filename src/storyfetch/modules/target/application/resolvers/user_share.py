"""User share resolver — forwarded user share payloads (STORY-35)."""

from __future__ import annotations

import json

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.identity_mapper import map_identity
from storyfetch.modules.target.domain.target import TargetEntityType


class UserShareResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.USER_SHARE

    def can_resolve(self, raw_input: str) -> bool:
        stripped = raw_input.strip()
        if not stripped.startswith("{"):
            return False
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return False
        return isinstance(data, dict) and data.get("type") == "user_share"

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        del context
        try:
            data = json.loads(raw_input.strip())
        except json.JSONDecodeError as exc:
            msg = "Invalid user share JSON"
            raise ResolverError(msg) from exc
        if not isinstance(data, dict) or data.get("type") != "user_share":
            msg = "Payload type must be user_share"
            raise ResolverError(msg)
        if "user_id" not in data:
            msg = "user_share payload must contain user_id"
            raise ResolverError(msg)
        return map_identity(
            telegram_user_id=int(data["user_id"]),
            username=data.get("username"),
            title=data.get("title"),
            entity_type=TargetEntityType.TELEGRAM_USER,
        )
