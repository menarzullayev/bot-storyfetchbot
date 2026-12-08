"""Tests for STORY-5 SQLAlchemy infrastructure."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from storyfetch.shared.config.models import AppSettings
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.engine import build_engine
from storyfetch.shared.db.lifecycle import (
    check_connection,
    get_engine,
    get_session_factory,
    shutdown_database,
    startup_database,
)
from storyfetch.shared.db.session import build_session_factory
from storyfetch.shared.logging import configure_app_logging, reset_logging_config


@pytest.fixture(autouse=True)
def _reset_logging() -> Iterator[None]:
    reset_logging_config()
    yield
    reset_logging_config()


@pytest.fixture(autouse=True)
async def _clean_db_state() -> AsyncIterator[None]:
    await shutdown_database()
    yield
    await shutdown_database()


@pytest.fixture
def sqlite_memory_url() -> str:
    return "sqlite+aiosqlite:///:memory:"


@pytest.fixture
def sqlite_file_url(tmp_path: Path) -> str:
    db_path = tmp_path / "test.db"
    return f"sqlite+aiosqlite:///{db_path}"


@pytest.mark.asyncio
async def test_build_engine_and_session_factory(sqlite_memory_url: str) -> None:
    engine = build_engine(sqlite_memory_url)
    factory = build_session_factory(engine)

    async with factory() as session:
        assert session is not None

    await engine.dispose()


@pytest.mark.asyncio
async def test_health_check(sqlite_memory_url: str) -> None:
    engine = build_engine(sqlite_memory_url)
    assert await check_connection(engine) is True
    await engine.dispose()


@pytest.mark.asyncio
async def test_startup_and_shutdown_lifecycle(sqlite_file_url: str) -> None:
    configure_app_logging(
        AppSettings.model_construct(
            name="Test",
            env="staging",
            version="0.0.1",
            log_level="ERROR",
        )
    )

    await startup_database(sqlite_file_url)
    engine = get_engine()
    assert isinstance(engine, AsyncEngine)

    factory = get_session_factory()
    async with factory() as session:
        assert session is not None

    await shutdown_database()

    with pytest.raises(RuntimeError, match="not initialized"):
        get_engine()


@pytest.mark.asyncio
async def test_startup_is_idempotent(sqlite_memory_url: str) -> None:
    await startup_database(sqlite_memory_url)
    first = get_engine()
    await startup_database(sqlite_memory_url)
    second = get_engine()
    assert first is second
    await shutdown_database()


@pytest.mark.asyncio
async def test_startup_creates_sqlite_parent_dir(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "dir" / "app.db"
    url = f"sqlite+aiosqlite:///{db_path}"

    await startup_database(url)
    assert db_path.is_file()
    await shutdown_database()


def test_base_is_declarative() -> None:
    assert hasattr(Base, "metadata")
