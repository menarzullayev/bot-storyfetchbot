"""Notification engine integration tests — EPIC-13."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from aiogram.types import Chat, InputMediaDocument, InputMediaPhoto, InputMediaVideo, Message

from storyfetch.config.loader import load_settings
from storyfetch.contracts.notification.types import DeliveryMediaItem
from storyfetch.contracts.providers.types import (
    DownloadResult,
    ProviderHealth,
    ProviderHealthStatus,
    StoryMetadata,
)
from storyfetch.contracts.resolvers.types import ResolvedTarget
from storyfetch.core.container import Container
from storyfetch.db.lifecycle import startup_database
from storyfetch.domain.job import JobQueue, JobStatus
from storyfetch.domain.notification import NotificationStatus
from storyfetch.domain.session import Session, SessionOwnerType, SessionRiskTier, SessionStatus
from storyfetch.domain.target import Target, TargetEntityType, TargetStatus
from storyfetch.domain.user import User, UserStatus
from storyfetch.domain.watch import Watch, WatchStatus
from storyfetch.services.delivery_tracking import DeliveryTracking
from storyfetch.services.media_delivery import MediaDeliveryService
from storyfetch.sessions.capabilities import DEFAULT_SESSION_CAPABILITIES


@dataclass
class SentMessage:
    chat_id: int
    method: str
    path: str | None = None
    text: str | None = None
    caption: str | None = None


def _fake_message(chat_id: int, message_id: int) -> Message:
    return Message(
        message_id=message_id,
        date=datetime.now(UTC),
        chat=Chat(id=chat_id, type="private"),
    )


@dataclass
class RecordingTelegramNotifier:
    """Test double implementing TelegramNotifierProtocol."""

    sent: list[SentMessage] = field(default_factory=list)
    fail_on_send: bool = False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        disable_notification: bool = False,
    ) -> Message:
        del disable_notification
        if self.fail_on_send:
            msg = "simulated send failure"
            raise RuntimeError(msg)
        self.sent.append(SentMessage(chat_id=chat_id, method="send_message", text=text))
        return _fake_message(chat_id, 1)

    async def send_photo(
        self,
        chat_id: int,
        photo_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        del disable_notification
        if self.fail_on_send:
            msg = "simulated send failure"
            raise RuntimeError(msg)
        self.sent.append(
            SentMessage(chat_id=chat_id, method="send_photo", path=photo_path, caption=caption)
        )
        return _fake_message(chat_id, 2)

    async def send_video(
        self,
        chat_id: int,
        video_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        del disable_notification
        if self.fail_on_send:
            msg = "simulated send failure"
            raise RuntimeError(msg)
        self.sent.append(
            SentMessage(chat_id=chat_id, method="send_video", path=video_path, caption=caption)
        )
        return _fake_message(chat_id, 3)

    async def send_document(
        self,
        chat_id: int,
        document_path: str,
        *,
        caption: str | None = None,
        disable_notification: bool = False,
    ) -> Message:
        del disable_notification
        if self.fail_on_send:
            msg = "simulated send failure"
            raise RuntimeError(msg)
        self.sent.append(
            SentMessage(
                chat_id=chat_id,
                method="send_document",
                path=document_path,
                caption=caption,
            )
        )
        return _fake_message(chat_id, 4)

    async def send_media_group(
        self,
        chat_id: int,
        media: list[InputMediaPhoto | InputMediaVideo | InputMediaDocument],
        *,
        disable_notification: bool = False,
    ) -> list[Message]:
        del disable_notification
        if self.fail_on_send:
            msg = "simulated send failure"
            raise RuntimeError(msg)
        self.sent.append(
            SentMessage(chat_id=chat_id, method="send_media_group", text=str(len(media)))
        )
        return [_fake_message(chat_id, 5)]


class StubDownloadProvider:
    name = "story"
    version = "test"

    def __init__(self, media_path: Path, media_type: str = "photo") -> None:
        self._media_path = media_path
        self._media_type = media_type

    async def resolve(self, target: ResolvedTarget, session_id: int) -> ResolvedTarget:
        del session_id
        return target

    async def fetch(
        self,
        target: ResolvedTarget,
        session_id: int,
        *,
        story_id: int | None = None,
    ) -> StoryMetadata:
        del session_id, story_id
        return StoryMetadata(
            target_telegram_user_id=target.telegram_user_id,
            stories=(),
            latest_story_id=None,
        )

    async def download(
        self,
        target: ResolvedTarget,
        session_id: int,
        story_id: int,
    ) -> DownloadResult:
        del target, session_id
        return DownloadResult(
            story_id=story_id,
            local_path=str(self._media_path),
            media_type=self._media_type,
            size_bytes=self._media_path.stat().st_size,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )

    def watch_capable(self) -> bool:
        return True

    async def validate(self) -> bool:
        return True

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(status=ProviderHealthStatus.HEALTHY)


async def _seed_watch_fixture(container: Container) -> tuple[Watch, int]:
    now = datetime.now(UTC)
    async with container.unit_of_work() as uow:
        user = await uow.users.add(
            User(
                id=None,
                telegram_user_id=880001,
                username="watcher",
                first_name="W",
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
                telegram_user_id=770001,
                username="storyuser",
                title="Story User",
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
        session = await uow.sessions.add(
            Session(
                id=None,
                owner_type=SessionOwnerType.USER,
                owner_id=user.id,  # type: ignore[arg-type]
                encrypted_session="enc:v1:test",
                risk_tier=SessionRiskTier.NORMAL,
                capabilities=list(DEFAULT_SESSION_CAPABILITIES),
                status=SessionStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()
    assert watch.id is not None
    assert session.id is not None
    return watch, session.id


@pytest.mark.asyncio
class TestNotificationEngine:
    async def test_schedule_creates_notification_and_job(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        watch, _ = await _seed_watch_fixture(container)

        job_ids = await services.notification_scheduling.schedule_notifications(
            [watch.id],  # type: ignore[list-item]
            20,
        )
        assert len(job_ids) == 1

        async with container.unit_of_work() as uow:
            pending = await uow.notifications.list_pending()
            assert len(pending) == 1
            assert pending[0].type == "watch_story"
            assert pending[0].payload["story_id"] == 20

    async def test_dispatcher_delivers_downloaded_story(
        self,
        alembic_db: str,
        tmp_path: Path,
    ) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        watch, _ = await _seed_watch_fixture(container)

        media_file = tmp_path / "story.jpg"
        media_file.write_bytes(b"fake-image")
        stub = StubDownloadProvider(media_file, media_type="photo")
        services.runtime_provider_registry.register(stub)
        await services.provider_registry.register_provider(stub, enabled=True)

        recorder = RecordingTelegramNotifier()
        services.media_delivery._notifier = recorder  # type: ignore[assignment]
        services.notification_dispatcher._media_delivery = services.media_delivery

        notification = await services.delivery_tracking.create_pending(
            user_id=watch.user_id,
            notification_type="watch_story",
            payload={
                "watch_id": watch.id,
                "story_id": 20,
                "target_id": watch.target_id,
            },
        )
        assert notification.id is not None

        await services.notification_dispatcher.dispatch(notification.id)

        assert len(recorder.sent) == 1
        assert recorder.sent[0].method == "send_photo"
        assert recorder.sent[0].chat_id == 880001

        async with container.unit_of_work() as uow:
            saved = await uow.notifications.get_by_id(notification.id)
            assert saved is not None
            assert saved.status == NotificationStatus.SENT
            updated_watch = await uow.watches.get_by_id(watch.id)  # type: ignore[arg-type]
            assert updated_watch is not None
            assert updated_watch.last_notified_story_id == 20

    async def test_media_delivery_routes_by_type(self) -> None:
        recorder = RecordingTelegramNotifier()
        service = MediaDeliveryService(recorder)  # type: ignore[arg-type]
        # Paths are labels for the recorder, never opened: no real file is touched.
        photo = DeliveryMediaItem(local_path="/tmp/a.jpg", media_type="photo")  # noqa: S108
        video = DeliveryMediaItem(local_path="/tmp/a.mp4", media_type="video")  # noqa: S108
        doc = DeliveryMediaItem(local_path="/tmp/a.bin", media_type="document")  # noqa: S108

        await service.deliver(1, photo)
        await service.deliver(1, video)
        await service.deliver(1, doc)
        assert [item.method for item in recorder.sent] == [
            "send_photo",
            "send_video",
            "send_document",
        ]

    async def test_delivery_retry_policy(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        retry = container.services.delivery_retry
        assert retry.should_retry(1, max_attempts=3) is True
        assert retry.should_retry(3, max_attempts=3) is False
        assert retry.compute_delay_seconds(2) == 60

    async def test_notification_worker_marks_failed_on_dead_letter(
        self,
        alembic_db: str,
        tmp_path: Path,
    ) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        watch, _ = await _seed_watch_fixture(container)

        media_file = tmp_path / "story.jpg"
        media_file.write_bytes(b"fake-image")
        stub = StubDownloadProvider(media_file)
        services.runtime_provider_registry.register(stub)
        await services.provider_registry.register_provider(stub, enabled=True)

        recorder = RecordingTelegramNotifier(fail_on_send=True)
        services.media_delivery._notifier = recorder  # type: ignore[assignment]
        services.notification_dispatcher._media_delivery = services.media_delivery

        notification = await services.delivery_tracking.create_pending(
            user_id=watch.user_id,
            notification_type="watch_story",
            payload={
                "watch_id": watch.id,
                "story_id": 20,
                "target_id": watch.target_id,
            },
        )
        assert notification.id is not None

        job = await services.queue.enqueue(
            JobQueue.WATCH_NOTIFY,
            "deliver_notification",
            {"notification_id": notification.id},
            max_attempts=1,
        )
        worker = services.worker_runner.get_worker(JobQueue.WATCH_NOTIFY)
        assert worker is not None
        claimed = await services.queue.claim_next(JobQueue.WATCH_NOTIFY)
        await worker._process_job(claimed[0])

        async with container.unit_of_work() as uow:
            saved = await uow.notifications.get_by_id(notification.id)
            assert saved is not None
            assert saved.status == NotificationStatus.FAILED
            reloaded_job = await uow.jobs.get_by_id(job.id)  # type: ignore[arg-type]
            assert reloaded_job is not None
            assert reloaded_job.status == JobStatus.DEAD_LETTER

    async def test_delivery_tracking_mark_sent_and_failed(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        tracking = DeliveryTracking(container._uow_factory)
        now = datetime.now(UTC)
        async with container.unit_of_work() as uow:
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=880002,
                    username="track",
                    first_name="T",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        created = await tracking.create_pending(
            user_id=user.id,  # type: ignore[arg-type]
            notification_type="watch_story",
            payload={"watch_id": 1, "story_id": 2, "target_id": 3},
        )
        sent = await tracking.mark_sent(created.id)  # type: ignore[arg-type]
        assert sent.status == NotificationStatus.SENT

        failed_note = await tracking.create_pending(
            user_id=user.id,  # type: ignore[arg-type]
            notification_type="watch_story",
            payload={"watch_id": 1, "story_id": 2, "target_id": 3},
        )
        failed = await tracking.mark_failed(failed_note.id)  # type: ignore[arg-type]
        assert failed.status == NotificationStatus.FAILED
