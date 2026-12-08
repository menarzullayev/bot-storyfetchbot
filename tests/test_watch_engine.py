"""Watch engine tests — STORY-110..117."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.story.application.contracts.types import StoryMediaItem, StoryMetadata
from storyfetch.modules.story.application.story_detection import StoryDetectionService
from storyfetch.modules.target.application.contracts.types import ResolvedTarget
from storyfetch.modules.target.domain.target import Target, TargetEntityType, TargetStatus
from storyfetch.modules.watch.application.activity import (
    compute_activity_score,
    has_pending_notification,
)
from storyfetch.modules.watch.application.scheduling import (
    compute_check_interval,
    compute_next_check,
    is_due_for_check,
)
from storyfetch.modules.watch.domain.watch import Watch, WatchStatus
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database

pytestmark = pytest.mark.usefixtures("settings_env")


def _target(**overrides: object) -> Target:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "id": 1,
        "entity_type": TargetEntityType.TELEGRAM_USER,
        "telegram_user_id": 100,
        "username": "alice",
        "title": "Alice",
        "last_story_id": 10,
        "last_story_date": now,
        "last_check_at": now - timedelta(hours=1),
        "status": TargetStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return Target(**data)  # type: ignore[arg-type]


def _watch(**overrides: object) -> Watch:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "id": 1,
        "user_id": 5,
        "target_id": 1,
        "last_notified_story_id": 8,
        "status": WatchStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return Watch(**data)  # type: ignore[arg-type]


class TestWatchActivity:
    def test_activity_score_increases_with_watchers(self) -> None:
        low = compute_activity_score(_target(), active_watcher_count=0)
        high = compute_activity_score(_target(), active_watcher_count=5)
        assert high > low

    def test_pending_notification_adr038(self) -> None:
        target = _target(last_story_id=15)
        watch = _watch(last_notified_story_id=10)
        assert has_pending_notification(target, watch)
        caught_up = _watch(last_notified_story_id=15)
        assert not has_pending_notification(target, caught_up)


class TestWatchScheduling:
    def test_high_activity_short_interval(self) -> None:
        settings = load_settings()
        interval = compute_check_interval(settings, activity_score=60.0)
        assert interval == settings.watch.min_check_interval_seconds

    def test_low_activity_long_interval(self) -> None:
        settings = load_settings()
        interval = compute_check_interval(settings, activity_score=0.0)
        assert interval == settings.watch.max_check_interval_seconds

    def test_is_due_for_check(self) -> None:
        now = datetime.now(UTC)
        due = _target(last_check_at=now - timedelta(hours=2))
        assert is_due_for_check(due, before=now)
        fresh = _target(last_check_at=now + timedelta(hours=1))
        assert not is_due_for_check(fresh, before=now)


class TestStoryDetection:
    def test_detects_new_story(self) -> None:
        service = StoryDetectionService()
        target = _target(last_story_id=10)
        metadata = StoryMetadata(
            target_telegram_user_id=100,
            stories=(
                StoryMediaItem(
                    story_id=12,
                    media_type="photo",
                    file_id=None,
                    file_unique_id=None,
                    duration=None,
                    width=None,
                    height=None,
                    is_protected=False,
                    caption=None,
                    date=datetime.now(UTC),
                ),
            ),
            latest_story_id=12,
        )
        result = service.detect(target, metadata, [_watch()], previous_story_id=10)
        assert result.is_new
        assert result.latest_story_id == 12
        assert len(result.watches_to_notify) == 1


@pytest.mark.asyncio
class TestWatchEngineIntegration:
    async def test_register_target_and_watch(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        resolved = ResolvedTarget(
            telegram_user_id=555001,
            username="watched",
            title="Watched",
            entity_type=TargetEntityType.TELEGRAM_USER,
        )
        target = await services.watch.register_target(resolved)
        assert target.telegram_user_id == 555001

        async with container.unit_of_work() as uow:
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=900001,
                    username="watcher",
                    first_name="Watcher",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )
            )
            await uow.commit()

        watch = await services.watch.create_watch(user.id, target.id)  # type: ignore[arg-type]
        assert watch.status == WatchStatus.ACTIVE

    async def test_notification_scheduling(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        now = datetime.now(UTC)
        async with container.unit_of_work() as uow:
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=900002,
                    username="notify",
                    first_name="N",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            target = await uow.targets.add(
                Target(
                    id=None,
                    entity_type=TargetEntityType.TELEGRAM_USER,
                    telegram_user_id=555002,
                    username="t",
                    title="T",
                    last_story_id=20,
                    last_story_date=now,
                    last_check_at=now,
                    status=TargetStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            watch = await uow.watches.add(
                Watch(
                    id=None,
                    user_id=user.id,  # type: ignore[arg-type]
                    target_id=target.id,  # type: ignore[arg-type]
                    last_notified_story_id=10,
                    status=WatchStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        job_ids = await services.notification_scheduling.schedule_notifications(
            [watch.id],  # type: ignore[list-item]
            20,
        )
        assert len(job_ids) == 1

        await services.notification_scheduling.deliver_notification(watch.id, 20)  # type: ignore[arg-type]
        async with container.unit_of_work() as uow:
            updated = await uow.watches.get_by_id(watch.id)  # type: ignore[arg-type]
            assert updated is not None
            assert updated.last_notified_story_id == 20

    async def test_dynamic_schedule(self) -> None:
        settings = load_settings()
        target = _target()
        schedule = compute_next_check(settings, target, activity_score=25.0)
        assert schedule.interval_seconds >= settings.watch.min_check_interval_seconds
        assert schedule.interval_seconds <= settings.watch.max_check_interval_seconds
