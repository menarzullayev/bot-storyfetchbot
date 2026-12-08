"""Watch service — target and watcher registry (STORY-111/112)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.modules.target.domain.target import Target, TargetStatus
from storyfetch.modules.watch.domain.watch import Watch, WatchStatus
from storyfetch.shared.db.uow import UnitOfWork


class WatchService:
    """Manages targets and watches — registry for watch engine."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def register_target(self, resolved: ResolvedTarget) -> Target:
        now = datetime.now(UTC)
        async with self._uow_factory() as uow:
            existing = await uow.targets.get_by_identity(
                resolved.entity_type,
                resolved.telegram_user_id,
            )
            if existing is not None:
                existing.update_snapshot(username=resolved.username, title=resolved.title)
                if existing.status != TargetStatus.ACTIVE:
                    existing.activate()
                saved = await uow.targets.save(existing)
                await uow.commit()
                return saved
            target = Target(
                id=None,
                entity_type=resolved.entity_type,
                telegram_user_id=resolved.telegram_user_id,
                username=resolved.username,
                title=resolved.title,
                last_story_id=None,
                last_story_date=None,
                last_check_at=None,
                status=TargetStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            created = await uow.targets.add(target)
            await uow.commit()
            return created

    async def create_watch(self, user_id: int, target_id: int) -> Watch:
        now = datetime.now(UTC)
        async with self._uow_factory() as uow:
            existing = await uow.watches.get_by_user_and_target(user_id, target_id)
            if existing is not None:
                if existing.status != WatchStatus.ACTIVE:
                    existing.activate()
                    saved = await uow.watches.save(existing)
                    await uow.commit()
                    return saved
                return existing
            watch = Watch(
                id=None,
                user_id=user_id,
                target_id=target_id,
                last_notified_story_id=None,
                status=WatchStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            created = await uow.watches.add(watch)
            await uow.commit()
            return created

    async def list_active_watches_for_target(self, target_id: int) -> list[Watch]:
        async with self._uow_factory() as uow:
            return await uow.watches.list_by_target(target_id, status=WatchStatus.ACTIVE)

    async def count_active_watchers(self, target_id: int) -> int:
        watches = await self.list_active_watches_for_target(target_id)
        return len(watches)

    async def list_active_watch_labels(self, user_id: int) -> list[str]:
        async with self._uow_factory() as uow:
            watches = await uow.watches.list_by_user(user_id, status=WatchStatus.ACTIVE)
            labels: list[str] = []
            for watch in watches:
                target = await uow.targets.get_by_id(watch.target_id)
                if target is None:
                    continue
                label = target.username or (
                    str(target.telegram_user_id) if target.telegram_user_id is not None else "?"
                )
                if label and not label.startswith("@"):
                    label = f"@{label}"
                labels.append(label)
            return labels
