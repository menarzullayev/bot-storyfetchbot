"""Session engine tests — STORY-80..87."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability, has_capability
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database


def _session(**overrides: object) -> Session:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "id": 1,
        "owner_type": SessionOwnerType.USER,
        "owner_id": 10,
        "encrypted_session": "enc",
        "risk_tier": SessionRiskTier.NORMAL,
        "capabilities": ["download", "watch", "profile"],
        "status": SessionStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return Session(**data)  # type: ignore[arg-type]


def _metrics(**overrides: object) -> SessionMetrics:
    now = datetime.now(UTC)
    data: dict[str, object] = {
        "id": 1,
        "session_id": 1,
        "health_score": 80.0,
        "success_rate": 0.9,
        "error_count": 0,
        "flood_wait_until": None,
        "last_used_at": None,
        "cooldown_until": None,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return SessionMetrics(**data)  # type: ignore[arg-type]


class TestSessionCapabilities:
    def test_has_capability(self) -> None:
        assert has_capability(["download", "watch"], SessionCapability.DOWNLOAD)
        assert not has_capability(["watch"], SessionCapability.DOWNLOAD)


class TestSessionMetrics:
    def test_record_success(self) -> None:
        m = _metrics(health_score=50.0, success_rate=0.5)
        m.record_success()
        assert m.health_score > 50.0
        assert m.success_rate > 0.5

    def test_record_failure(self) -> None:
        m = _metrics()
        m.record_failure()
        assert m.error_count == 1
        assert m.health_score < 80.0

    def test_cooldown_blocks_availability(self) -> None:
        future = datetime.now(UTC) + timedelta(minutes=5)
        m = _metrics(cooldown_until=future)
        assert not m.is_available()

    def test_enter_and_clear_cooldown(self) -> None:
        m = _metrics()
        until = datetime.now(UTC) + timedelta(seconds=30)
        m.enter_cooldown(until)
        assert m.cooldown_until == until
        m.clear_cooldown()
        assert m.cooldown_until is None


class TestSessionSelector:
    def test_scores_trusted_higher(self) -> None:
        from storyfetch.modules.session.application.session_selection import SessionSelector

        selector = SessionSelector()
        trusted = selector.score(
            _session(risk_tier=SessionRiskTier.TRUSTED),
            _metrics(),
        )
        quarantine = selector.score(
            _session(risk_tier=SessionRiskTier.QUARANTINE),
            _metrics(),
        )
        assert trusted > quarantine

    def test_select_best_skips_missing_capability(self) -> None:
        from storyfetch.modules.session.application.session_selection import SessionSelector

        selector = SessionSelector()
        result = selector.select_best(
            [(_session(capabilities=["watch"]), _metrics())],
            required_capability=SessionCapability.DOWNLOAD,
        )
        assert result is None


@pytest.mark.asyncio
class TestSessionEngineIntegration:
    async def test_ensure_metrics_creates_row(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        now = datetime.now(UTC)
        session = Session(
            id=None,
            owner_type=SessionOwnerType.SHARED,
            owner_id=None,
            encrypted_session="encrypted_blob",
            risk_tier=SessionRiskTier.TRUSTED,
            capabilities=["download", "watch"],
            status=SessionStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        async with container.unit_of_work() as uow:
            stored = await uow.sessions.add(session)
            await uow.commit()
        metrics = await services.session_registry.ensure_metrics(stored.id)  # type: ignore[arg-type]
        assert metrics.session_id == stored.id
        assert metrics.health_score == 50.0

    async def test_session_selection_picks_active(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        now = datetime.now(UTC)
        async with container.unit_of_work() as uow:
            session = await uow.sessions.add(
                Session(
                    id=None,
                    owner_type=SessionOwnerType.SHARED,
                    owner_id=None,
                    encrypted_session="blob",
                    risk_tier=SessionRiskTier.TRUSTED,
                    capabilities=["download", "watch", "profile"],
                    status=SessionStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()
        await services.session_registry.ensure_metrics(session.id)  # type: ignore[arg-type]
        scored = await services.session_selection.select_for_capability(SessionCapability.DOWNLOAD)
        assert scored is not None
        assert scored.session.id == session.id

    async def test_cooldown_manager(self, alembic_db: str) -> None:
        await startup_database(alembic_db)
        container = Container.create(load_settings())
        container.mark_ready()
        services = container.services
        now = datetime.now(UTC)
        async with container.unit_of_work() as uow:
            session = await uow.sessions.add(
                Session(
                    id=None,
                    owner_type=SessionOwnerType.SHARED,
                    owner_id=None,
                    encrypted_session="blob",
                    risk_tier=SessionRiskTier.NORMAL,
                    capabilities=["download"],
                    status=SessionStatus.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            )
            await uow.commit()
        metrics = await services.session_registry.ensure_metrics(session.id)  # type: ignore[arg-type]
        saved_session, saved_metrics = await services.cooldown_manager.enter_cooldown(
            session,
            metrics,
        )
        assert saved_session.status == SessionStatus.COOLDOWN
        assert saved_metrics.cooldown_until is not None
