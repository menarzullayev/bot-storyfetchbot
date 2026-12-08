"""Repository integration tests — STORY-7."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.billing.domain.entitlement import Entitlement
from storyfetch.modules.billing.domain.payment import Payment, PaymentProvider, PaymentStatus
from storyfetch.modules.billing.domain.subscription import Subscription, SubscriptionStatus
from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus
from storyfetch.modules.notification.domain.notification import Notification, NotificationStatus
from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.story.domain.provider_registry import ProviderRegistry
from storyfetch.modules.target.domain.target import Target, TargetEntityType, TargetStatus
from storyfetch.modules.watch.domain.watch import Watch, WatchStatus
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.repos.exceptions import EntityNotFoundError


@pytest.fixture
async def uow(alembic_db: str) -> UnitOfWork:
    await startup_database(alembic_db)
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.unit_of_work()


def _now() -> datetime:
    return datetime.now(UTC)


def _user(**overrides: object) -> User:
    now = _now()
    data: dict[str, object] = {
        "id": None,
        "telegram_user_id": 800001,
        "username": "alice",
        "first_name": "Alice",
        "last_name": None,
        "language": "en",
        "status": UserStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return User(**data)  # type: ignore[arg-type]


@pytest.mark.asyncio
class TestUserRepository:
    async def test_create_query_update_commit(self, uow: UnitOfWork) -> None:
        async with uow:
            await uow.users.add(_user())
            await uow.commit()

        async with uow:
            found = await uow.users.get_by_telegram_user_id(800001)
            assert found is not None
            assert found.username == "alice"

            found.username = "alice_updated"
            found._touch()
            saved = await uow.users.save(found)
            await uow.commit()

        async with uow:
            updated = await uow.users.get_by_id(saved.id)  # type: ignore[arg-type]
            assert updated is not None
            assert updated.username == "alice_updated"

    async def test_rollback_discards_changes(self, uow: UnitOfWork) -> None:
        async with uow:
            await uow.users.add(_user(telegram_user_id=800002))
            await uow.rollback()

        async with uow:
            assert await uow.users.get_by_telegram_user_id(800002) is None


@pytest.mark.asyncio
class TestSessionRepository:
    async def test_create_and_list_by_owner(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800010))
            await uow.commit()

        async with uow:
            session = Session(
                id=None,
                owner_type=SessionOwnerType.USER,
                owner_id=user.id,
                encrypted_session="encrypted-blob",
                risk_tier=SessionRiskTier.NORMAL,
                capabilities=["stories"],
                status=SessionStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            created = await uow.sessions.add(session)
            await uow.commit()

        async with uow:
            rows = await uow.sessions.list_by_owner(SessionOwnerType.USER, user.id)
            assert len(rows) == 1
            assert rows[0].id == created.id


@pytest.mark.asyncio
class TestTargetRepository:
    async def test_get_by_identity_and_save(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            target = Target(
                id=None,
                entity_type=TargetEntityType.TELEGRAM_USER,
                telegram_user_id=700001,
                username="target_user",
                title=None,
                last_story_id=None,
                last_story_date=None,
                last_check_at=None,
                status=TargetStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            created = await uow.targets.add(target)
            await uow.commit()

        async with uow:
            found = await uow.targets.get_by_identity(
                TargetEntityType.TELEGRAM_USER,
                700001,
            )
            assert found is not None
            found.update_snapshot(username="renamed")
            await uow.targets.save(found)
            await uow.commit()

        async with uow:
            updated = await uow.targets.get_by_id(created.id)  # type: ignore[arg-type]
            assert updated is not None
            assert updated.username == "renamed"


@pytest.mark.asyncio
class TestWatchRepository:
    async def test_create_and_get_by_user_and_target(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800020))
            target = await uow.targets.add(
                Target(
                    id=None,
                    entity_type=TargetEntityType.TELEGRAM_USER,
                    telegram_user_id=700020,
                    username=None,
                    title=None,
                    last_story_id=None,
                    last_story_date=None,
                    last_check_at=None,
                    status=TargetStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()

        async with uow:
            watch = Watch(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                target_id=target.id,  # type: ignore[arg-type]
                last_notified_story_id=None,
                status=WatchStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
            await uow.watches.add(watch)
            await uow.commit()

        async with uow:
            found = await uow.watches.get_by_user_and_target(
                user.id,  # type: ignore[arg-type]
                target.id,  # type: ignore[arg-type]
            )
            assert found is not None


@pytest.mark.asyncio
class TestJobRepository:
    async def test_find_due_jobs(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            job = Job(
                id=None,
                queue=JobQueue.WATCH_CHECK,
                type="check_target",
                payload={"target_id": 1},
                status=JobStatus.PENDING,
                attempts=0,
                max_attempts=3,
                scheduled_at=now - timedelta(minutes=5),
                started_at=None,
                finished_at=None,
                created_at=now,
                updated_at=now,
            )
            await uow.jobs.add(job)
            await uow.commit()

        async with uow:
            due = await uow.jobs.find_due_jobs(JobQueue.WATCH_CHECK, before=now)
            assert len(due) == 1
            assert due[0].type == "check_target"


@pytest.mark.asyncio
class TestPaymentRepository:
    async def test_external_reference_lookup(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800030))
            await uow.commit()

        async with uow:
            payment = Payment(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                provider=PaymentProvider.CLICK,
                amount=Decimal("1000.0000"),
                currency="UZS",
                status=PaymentStatus.PENDING,
                external_reference="click-abc",
                metadata={"invoice": "1"},
                created_at=now,
                updated_at=now,
            )
            await uow.payments.add(payment)
            await uow.commit()

        async with uow:
            found = await uow.payments.get_by_external_reference(
                PaymentProvider.CLICK,
                "click-abc",
            )
            assert found is not None


@pytest.mark.asyncio
class TestSubscriptionRepository:
    async def test_get_active_subscription(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800040))
            await uow.commit()

        async with uow:
            sub = Subscription(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                plan_code="premium_monthly",
                status=SubscriptionStatus.ACTIVE,
                started_at=now - timedelta(days=1),
                expires_at=now + timedelta(days=29),
                source_payment_id=None,
                created_at=now,
                updated_at=now,
            )
            await uow.subscriptions.add(sub)
            await uow.commit()

        async with uow:
            active = await uow.subscriptions.get_active_subscription(user.id)  # type: ignore[arg-type]
            assert active is not None
            assert active.plan_code == "premium_monthly"


@pytest.mark.asyncio
class TestEntitlementRepository:
    async def test_get_active_entitlements(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800050))
            await uow.commit()

        async with uow:
            active = Entitlement(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                key="downloads_per_day",
                value="50",
                expires_at=now + timedelta(days=1),
                created_at=now,
                updated_at=now,
            )
            expired = Entitlement(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                key="watch_slots",
                value="3",
                expires_at=now - timedelta(days=1),
                created_at=now,
                updated_at=now,
            )
            await uow.entitlements.add(active)
            await uow.entitlements.add(expired)
            await uow.commit()

        async with uow:
            rows = await uow.entitlements.get_active_entitlements(user.id)  # type: ignore[arg-type]
            assert len(rows) == 1
            assert rows[0].key == "downloads_per_day"


@pytest.mark.asyncio
class TestNotificationRepository:
    async def test_mark_sent_via_save(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            user = await uow.users.add(_user(telegram_user_id=800060))
            await uow.commit()

        async with uow:
            note = Notification(
                id=None,
                user_id=user.id,  # type: ignore[arg-type]
                type="story_ready",
                payload={"story_id": 1},
                status=NotificationStatus.PENDING,
                sent_at=None,
                created_at=now,
                updated_at=now,
            )
            created = await uow.notifications.add(note)
            await uow.commit()

        async with uow:
            pending = await uow.notifications.list_pending()
            assert len(pending) == 1
            pending[0].mark_sent()
            await uow.notifications.save(pending[0])
            await uow.commit()

        async with uow:
            saved = await uow.notifications.get_by_id(created.id)  # type: ignore[arg-type]
            assert saved is not None
            assert saved.status == NotificationStatus.SENT


@pytest.mark.asyncio
class TestProviderRegistryRepository:
    async def test_enable_disable_and_duplicate_rejected(self, uow: UnitOfWork) -> None:
        now = _now()
        async with uow:
            entry = ProviderRegistry(
                id=None,
                provider_name="story_provider",
                provider_version="v1",
                enabled=False,
                created_at=now,
                updated_at=now,
            )
            await uow.provider_registry.add(entry)
            await uow.commit()

        async with uow:
            found = await uow.provider_registry.get_by_name_version("story_provider", "v1")
            assert found is not None
            found.enable()
            await uow.provider_registry.save(found)
            await uow.commit()

        async with uow:
            enabled = await uow.provider_registry.list_enabled()
            assert len(enabled) == 1

        async with uow:
            duplicate = ProviderRegistry(
                id=None,
                provider_name="story_provider",
                provider_version="v1",
                enabled=False,
                created_at=now,
                updated_at=now,
            )
            with pytest.raises(IntegrityError):
                await uow.provider_registry.add(duplicate)
            await uow.rollback()

    async def test_save_missing_raises(self, uow: UnitOfWork) -> None:
        now = _now()
        missing = User(
            id=999999,
            telegram_user_id=1,
            username=None,
            first_name=None,
            last_name=None,
            language="en",
            status=UserStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        async with uow:
            with pytest.raises(EntityNotFoundError):
                await uow.users.save(missing)
