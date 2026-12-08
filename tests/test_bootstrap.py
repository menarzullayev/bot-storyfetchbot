"""Application bootstrap tests — STORY-9."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from storyfetch.runtime.bootstrap import bootstrap, shutdown_application
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import get_engine
from storyfetch.shared.logging import EventNames, reset_logging_config


@pytest.fixture(autouse=True)
def _reset_logging() -> Iterator[None]:
    reset_logging_config()
    yield
    reset_logging_config()


def test_lifecycle_event_names_are_catalogued() -> None:
    assert EventNames.APP_STARTED.value == "app_started"
    assert EventNames.APP_READY.value == "app_ready"
    assert EventNames.APP_STOPPING.value == "app_stopping"
    assert EventNames.APP_STOPPED.value == "app_stopped"


@pytest.mark.asyncio
async def test_bootstrap_initializes_container_and_database(alembic_db: str) -> None:
    settings = load_settings()
    container = await bootstrap(settings)

    assert container.is_ready
    assert Container.get() is container
    engine = get_engine()
    assert engine is not None

    await shutdown_application()
    with pytest.raises(RuntimeError, match="not initialized"):
        Container.get()


@pytest.mark.asyncio
async def test_shutdown_disposes_database(alembic_db: str) -> None:
    settings = load_settings()
    await bootstrap(settings)
    await shutdown_application()

    with pytest.raises(RuntimeError, match="not initialized"):
        get_engine()
