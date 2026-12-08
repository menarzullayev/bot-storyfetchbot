"""Dependency container tests — STORY-8."""

from __future__ import annotations

import pytest

from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database
from storyfetch.shared.db.uow import UnitOfWork


@pytest.mark.asyncio
async def test_container_singleton(alembic_db: str) -> None:
    settings = load_settings()
    first = Container.create(settings)
    second = Container.create(settings)
    assert first is second


@pytest.mark.asyncio
async def test_container_requires_ready_before_engine(alembic_db: str) -> None:
    settings = load_settings()
    container = Container.create(settings)
    with pytest.raises(RuntimeError, match="not ready"):
        _ = container.engine


@pytest.mark.asyncio
async def test_container_resolves_uow_and_repositories(alembic_db: str) -> None:
    settings = load_settings()
    await startup_database(alembic_db)
    container = Container.create(settings)
    container.mark_ready()

    uow = container.unit_of_work()
    assert isinstance(uow, UnitOfWork)

    async with uow:
        assert uow.users is not None
        assert uow.subscriptions is not None
        assert uow.provider_registry is not None


@pytest.mark.asyncio
async def test_container_logger_is_singleton(alembic_db: str) -> None:
    settings = load_settings()
    container = Container.create(settings)
    assert container.logger is container.logger
