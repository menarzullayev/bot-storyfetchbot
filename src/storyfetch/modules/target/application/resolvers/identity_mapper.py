"""Canonical identity mapper — normalizes resolver output (STORY-37)."""

from __future__ import annotations

from storyfetch.modules.target.application.contracts.types import (
    ResolvedTarget,
    UsernameLookupResult,
)
from storyfetch.modules.target.domain.target import TargetEntityType


def map_lookup_result(result: UsernameLookupResult) -> ResolvedTarget:
    return ResolvedTarget(
        telegram_user_id=result.telegram_user_id,
        username=result.username,
        title=result.title,
        entity_type=result.entity_type,
    )


def map_identity(
    *,
    telegram_user_id: int,
    username: str | None = None,
    title: str | None = None,
    entity_type: TargetEntityType = TargetEntityType.TELEGRAM_USER,
) -> ResolvedTarget:
    if telegram_user_id <= 0:
        msg = "telegram_user_id must be positive"
        raise ValueError(msg)
    return ResolvedTarget(
        telegram_user_id=telegram_user_id,
        username=username,
        title=title,
        entity_type=entity_type,
    )
