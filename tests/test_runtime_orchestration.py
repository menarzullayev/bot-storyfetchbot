"""P0 runtime orchestration tests."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from storyfetch.config.loader import load_settings
from storyfetch.contracts.providers.types import DownloadResult, StoryMediaItem, StoryMetadata
from storyfetch.contracts.resolvers.types import ResolvedTarget, UsernameLookupResult
from storyfetch.core.bootstrap import bootstrap, shutdown_application
from storyfetch.core.container import Container
from storyfetch.db.lifecycle import startup_database
from storyfetch.domain.job import Job, JobQueue, JobStatus
from storyfetch.domain.session import Session, SessionOwnerType, SessionRiskTier, SessionStatus
from storyfetch.domain.target import Target, TargetEntityType, TargetStatus
from storyfetch.domain.user import User, UserStatus
from storyfetch.services.session_selection import SessionSelectionService
from storyfetch.services.username_lookup import UsernameLookupService
from storyfetch.sessions.capabilities import DEFAULT_SESSION_CAPABILITIES
from storyfetch.sessions.encryption import encrypt_session
from storyfetch.workers.media import MediaWorker


async def _lookup(username: str) -> UsernameLookupResult:
    return UsernameLookupResult(
        telegram_user_id=424242,
        username=username,
        title="Lookup User",
        entity_type=TargetEntityType.TELEGRAM_USER,
    )


@pytest.mark.asyncio
class TestBootstrapOrchestration:
    async def test_bootstrap_starts_workers_and_stops_on_shutdown(self, alembic_db: str) -> None:
        settings = load_settings()
        container = await bootstrap(settings)
        runner = container.services.worker_runner

        assert all(worker.is_running for worker in runner.workers)

        await shutdown_application()
        assert all(not worker.is_running for worker in runner.workers)

    async def test_bootstrap_restores_active_sessions(self, alembic_db: str, monkeypatch) -> None:
        await startup_database(alembic_db)
        settings = load_settings()
        container_pre = Container.create(settings)
        container_pre.mark_ready()
        services_pre = container_pre.services

        async with container_pre.unit_of_work() as uow:
            now = datetime.now(UTC)
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=88001,
                    username="restore_user",
                    first_name="Restore",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        assert user.id is not None
        raw = "1AQFakeSessionForRestoreTest=="
        stored = await services_pre.session_storage.store(owner_user_id=user.id, raw_session=raw)
        assert stored.id is not None

        from storyfetch.userbot.manager import UserbotManager
        from storyfetch.userbot.validators import ValidationResult

        mock_client = MagicMock()
        mock_client.is_connected = False
        mock_client.connect = AsyncMock()

        def fake_create_client(
            self: UserbotManager,
            *,
            session_id: int,
            session_string: str | None = None,
        ) -> MagicMock:
            self._clients[session_id] = mock_client
            return mock_client

        monkeypatch.setattr(UserbotManager, "create_client", fake_create_client)
        monkeypatch.setattr(
            UserbotManager,
            "validate",
            AsyncMock(return_value=ValidationResult(valid=True, reason=None)),
        )
        monkeypatch.setattr(
            UserbotManager,
            "connect",
            AsyncMock(return_value=mock_client),
        )

        Container.reset()
        container = await bootstrap(settings)
        client = container.services.userbot_manager.get_client(stored.id)  # type: ignore[arg-type]
        assert client is not None

        await shutdown_application()


@pytest.mark.asyncio
class TestUsernameLookupWiring:
    async def test_container_resolver_uses_lookup(self, alembic_db: str, monkeypatch) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services

        now = datetime.now(UTC)
        async with container.unit_of_work() as uow:
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=88002,
                    username="lookup_user",
                    first_name="Lookup",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.sessions.add(
                Session(
                    id=None,
                    owner_type=SessionOwnerType.USER,
                    owner_id=user.id,  # type: ignore[arg-type]
                    encrypted_session=encrypt_session(
                        "fake-session",
                        load_settings().security.encryption_key,
                    ),
                    risk_tier=SessionRiskTier.NORMAL,
                    capabilities=DEFAULT_SESSION_CAPABILITIES,
                    status=SessionStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        mock_chat = MagicMock()
        mock_chat.id = 999888
        mock_chat.username = "alice"
        mock_chat.first_name = "Alice"
        mock_chat.title = None
        mock_chat.type = "private"

        mock_client = MagicMock()
        mock_client.is_connected = True
        mock_client.get_chat = AsyncMock(return_value=mock_chat)
        monkeypatch.setattr(
            services.userbot_manager,
            "get_client",
            MagicMock(return_value=mock_client),
        )

        result = await services.universal_resolver.resolve("@alice")
        assert result.telegram_user_id == 999888
        assert result.username == "alice"

    async def test_username_lookup_service_maps_chat(self) -> None:
        session_selection = AsyncMock(spec=SessionSelectionService)
        scored_session = MagicMock()
        scored_session.session.id = 7
        session_selection.select_for_capability = AsyncMock(return_value=scored_session)

        userbot_manager = MagicMock()
        mock_chat = MagicMock()
        mock_chat.id = 555
        mock_chat.username = "bob"
        mock_chat.first_name = "Bob"
        mock_chat.type = "private"
        mock_client = MagicMock()
        mock_client.is_connected = True
        mock_client.get_chat = AsyncMock(return_value=mock_chat)
        userbot_manager.get_client.return_value = mock_client

        service = UsernameLookupService(session_selection, userbot_manager)
        result = await service.lookup("bob")
        assert result.telegram_user_id == 555
        assert result.username == "bob"


@pytest.mark.asyncio
class TestWatchSessionAssignment:
    async def test_enqueue_due_checks_assigns_session_id(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        now = datetime.now(UTC)

        async with container.unit_of_work() as uow:
            user = await uow.users.add(
                User(
                    id=None,
                    telegram_user_id=88003,
                    username="watch_user",
                    first_name="Watch",
                    last_name=None,
                    language="en",
                    status=UserStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            session = await uow.sessions.add(
                Session(
                    id=None,
                    owner_type=SessionOwnerType.USER,
                    owner_id=user.id,  # type: ignore[arg-type]
                    encrypted_session=encrypt_session(
                        "fake",
                        load_settings().security.encryption_key,
                    ),
                    risk_tier=SessionRiskTier.NORMAL,
                    capabilities=DEFAULT_SESSION_CAPABILITIES,
                    status=SessionStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            target = await uow.targets.add(
                Target(
                    id=None,
                    entity_type=TargetEntityType.TELEGRAM_USER,
                    telegram_user_id=777001,
                    username="due_target",
                    title="Due",
                    last_story_id=None,
                    last_story_date=None,
                    last_check_at=now - datetime.resolution,
                    status=TargetStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        job_ids = await services.polling.enqueue_due_checks()
        assert len(job_ids) == 1

        claimed = await services.queue.claim_next(JobQueue.WATCH_CHECK)
        assert claimed[0].payload["target_id"] == target.id
        assert claimed[0].payload["session_id"] == session.id


@pytest.mark.asyncio
class TestUserDownloadFlow:
    async def test_media_worker_user_download_delivers(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services

        resolved = ResolvedTarget(
            telegram_user_id=123,
            username="target",
            title="Target",
            entity_type=TargetEntityType.TELEGRAM_USER,
        )
        story_service = services.story
        story_service.resolve_input = AsyncMock(return_value=resolved)  # type: ignore[method-assign]

        scored = MagicMock()
        scored.session.id = 3
        session_selection = AsyncMock(spec=SessionSelectionService)
        session_selection.select_for_capability = AsyncMock(return_value=scored)

        metadata = StoryMetadata(
            target_telegram_user_id=123,
            stories=(
                StoryMediaItem(
                    story_id=99,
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
            latest_story_id=99,
        )
        story_service.fetch_stories = AsyncMock(return_value=metadata)  # type: ignore[method-assign]
        story_service.download_story = AsyncMock(  # type: ignore[method-assign]
            return_value=DownloadResult(
                story_id=99,
                local_path="/tmp/story.jpg",  # noqa: S108 - label only, never opened
                media_type="photo",
                size_bytes=100,
                expires_at=datetime.now(UTC),
            )
        )

        media_delivery = AsyncMock()
        worker = MediaWorker(
            JobQueue.MEDIA_FREE,
            services.queue,
            story_service,
            session_selection=session_selection,
            media_delivery=media_delivery,
        )

        job = Job(
            id=1,
            queue=JobQueue.MEDIA_FREE,
            type="user_download",
            payload={"raw_input": "@target", "chat_id": 5555},
            status=JobStatus.RUNNING,
            attempts=1,
            max_attempts=3,
            scheduled_at=None,
            started_at=datetime.now(UTC),
            finished_at=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        await worker.handle(job)
        media_delivery.deliver.assert_awaited_once()
