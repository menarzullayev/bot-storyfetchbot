"""Session storage and logout service integration tests."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from storyfetch.modules.session.domain.session import SessionOwnerType, SessionStatus
from storyfetch.modules.session.infrastructure.encryption import encrypt_session
from storyfetch.runtime.bootstrap import bootstrap, shutdown_application
from storyfetch.shared.config.loader import load_settings


@pytest.mark.asyncio
async def test_session_storage_store_and_load(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    services = container.services

    async with container.unit_of_work() as uow:
        from storyfetch.modules.account.domain.user import User, UserStatus

        now = datetime.now(UTC)
        user = await uow.users.add(
            User(
                id=None,
                telegram_user_id=9001,
                username="tester",
                first_name="Test",
                last_name=None,
                language="en",
                status=UserStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    assert user.id is not None
    raw = "1AQFakeSessionStringForIntegrationTests=="
    stored = await services.session_storage.store(owner_user_id=user.id, raw_session=raw)
    assert stored.id is not None
    assert stored.encrypted_session.startswith("enc:v1:")
    assert raw not in stored.encrypted_session

    loaded_session, loaded_raw = await services.session_storage.load(stored.id)
    assert loaded_raw == raw
    assert loaded_session.id == stored.id

    await shutdown_application()


@pytest.mark.asyncio
async def test_logout_marks_session_deleted(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    services = container.services

    async with container.unit_of_work() as uow:
        from storyfetch.modules.account.domain.user import User, UserStatus

        now = datetime.now(UTC)
        user = await uow.users.add(
            User(
                id=None,
                telegram_user_id=9002,
                username="logout_user",
                first_name="Logout",
                last_name=None,
                language="en",
                status=UserStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    assert user.id is not None
    await services.session_storage.store(
        owner_user_id=user.id,
        raw_session="1AQFakeSessionForLogoutTest==",
    )

    result = await services.logout.logout_user(user_id=user.id)
    assert result.success is True

    async with container.unit_of_work() as uow:
        sessions = await uow.sessions.list_by_owner(
            SessionOwnerType.USER,
            user.id,
            status=SessionStatus.DELETED,
        )
    assert len(sessions) == 1

    await shutdown_application()


@pytest.mark.asyncio
async def test_login_start_detects_existing_active_session(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)
    services = container.services

    async with container.unit_of_work() as uow:
        from storyfetch.modules.account.domain.user import User, UserStatus

        now = datetime.now(UTC)
        user = await uow.users.add(
            User(
                id=None,
                telegram_user_id=9003,
                username="login_user",
                first_name="Login",
                last_name=None,
                language="en",
                status=UserStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    assert user.id is not None
    await services.session_storage.store(
        owner_user_id=user.id,
        raw_session="1AQFakeSessionForLoginGuardTest==",
    )

    start = await services.login.start_login(
        user_id=user.id,
        telegram_user_id=user.telegram_user_id,
    )
    assert start.message_key == "login-already-active"

    await shutdown_application()


@pytest.mark.asyncio
async def test_session_validation_marks_invalid_on_bad_blob(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)

    async with container.unit_of_work() as uow:
        from storyfetch.modules.account.domain.user import User, UserStatus
        from storyfetch.modules.session.domain.session import (
            Session,
            SessionOwnerType,
            SessionRiskTier,
            SessionStatus,
        )

        now = datetime.now(UTC)
        user = await uow.users.add(
            User(
                id=None,
                telegram_user_id=9004,
                username="invalid_user",
                first_name="Invalid",
                last_name=None,
                language="en",
                status=UserStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

        assert user.id is not None
        session = await uow.sessions.add(
            Session(
                id=None,
                owner_type=SessionOwnerType.USER,
                owner_id=user.id,
                encrypted_session=encrypt_session(
                    "not-a-real-session",
                    settings.security.encryption_key,
                ),
                risk_tier=SessionRiskTier.NORMAL,
                capabilities=[],
                status=SessionStatus.ACTIVE,
                created_at=now,
                updated_at=now,
            )
        )
        await uow.commit()

    assert session.id is not None
    report = await container.services.session_validation.validate_session(session.id)
    assert report.result.valid is False

    async with container.unit_of_work() as uow:
        reloaded = await uow.sessions.get_by_id(session.id)
    assert reloaded is not None
    assert reloaded.status == SessionStatus.INVALID

    await shutdown_application()
