"""Contact resolver — shared contact payloads (STORY-34)."""

from __future__ import annotations

import json

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import ResolvedTarget, ResolverInputType
from storyfetch.modules.target.application.resolvers.identity_mapper import map_identity
from storyfetch.modules.target.domain.target import TargetEntityType


class ContactResolver:
    @property
    def input_type(self) -> ResolverInputType:
        return ResolverInputType.CONTACT

    def can_resolve(self, raw_input: str) -> bool:
        stripped = raw_input.strip()
        if not stripped.startswith("{"):
            return False
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return False
        return isinstance(data, dict) and "user_id" in data

    async def resolve(self, raw_input: str, context: ResolverContext) -> ResolvedTarget:
        del context
        try:
            data = json.loads(raw_input.strip())
        except json.JSONDecodeError as exc:
            msg = "Invalid contact JSON"
            raise ResolverError(msg) from exc
        if not isinstance(data, dict) or "user_id" not in data:
            msg = "Contact payload must contain user_id"
            raise ResolverError(msg)
        user_id = int(data["user_id"])
        first_name = data.get("first_name")
        last_name = data.get("last_name")
        title = None
        if first_name or last_name:
            title = " ".join(part for part in (first_name, last_name) if part)
        return map_identity(
            telegram_user_id=user_id,
            username=data.get("username"),
            title=title,
            entity_type=TargetEntityType.TELEGRAM_USER,
        )
