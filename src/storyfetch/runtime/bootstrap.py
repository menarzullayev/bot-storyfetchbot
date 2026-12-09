"""Application lifecycle — STORY-9 bootstrap and shutdown."""

from __future__ import annotations

from typing import TYPE_CHECKING

from storyfetch.runtime.container import Container
from storyfetch.runtime.health import READINESS
from storyfetch.shared.db.lifecycle import check_connection, shutdown_database, startup_database
from storyfetch.shared.logging import EventNames, configure_app_logging, get_logger

if TYPE_CHECKING:
    from storyfetch.shared.config.models import Settings


async def bootstrap(settings: Settings, *, db_echo: bool = False) -> Container:
    """Full application startup: settings → logging → DB → container ready."""
    configure_app_logging(settings.app)
    logger = get_logger("storyfetch.app")
    logger.info(
        event=EventNames.APP_STARTED,
        app_name=settings.app.name,
        app_env=settings.app.env,
        app_version=settings.app.version,
        log_level=settings.app.log_level,
    )

    container = Container.create(settings)
    await startup_database(settings.database.url, echo=db_echo)
    await check_connection()
    READINESS.set_db(True)
    container.mark_ready()

    # Load runtime emoji overrides into in-memory caches for keyboard/text rendering.
    try:
        from storyfetch.presentation.bot.emojis.db_catalog import refresh_emoji_db_cache

        async with container.session_factory() as session:
            await refresh_emoji_db_cache(session)
    except Exception:  # noqa: S110 - emoji override cache is non-critical; JSON seed fallback
        pass

    services = container.services
    story_provider = services.runtime_provider_registry.get("story", "1")
    await services.provider_registry.register_provider(story_provider, enabled=True)

    restore_result = await services.session_restore.restore_all_active()
    await services.worker_runner.start_all()

    logger.info(
        event=EventNames.APP_READY,
        workers_started=len(services.worker_runner.workers),
        sessions_restored=restore_result.success_count,
        sessions_restore_failed=restore_result.failure_count,
    )
    return container


async def shutdown_application() -> None:
    """Graceful shutdown: stop services → dispose database → clear container."""
    logger = get_logger("storyfetch.app")
    logger.info(event=EventNames.APP_STOPPING)

    container = Container.try_get()
    if container is not None:
        await container.shutdown_services()
        container.mark_stopped()

    await shutdown_database()
    Container.reset()

    logger.info(event=EventNames.APP_STOPPED)


def log_startup(settings: Settings) -> None:
    """Configure logging and emit APP_STARTED — legacy helper."""
    configure_app_logging(settings.app)
    logger = get_logger("storyfetch.app")
    logger.info(
        event=EventNames.APP_STARTED,
        app_name=settings.app.name,
        app_env=settings.app.env,
        app_version=settings.app.version,
        log_level=settings.app.log_level,
    )


async def startup_app(settings: Settings, *, db_echo: bool = False) -> Container:
    """Backward-compatible alias for bootstrap()."""
    return await bootstrap(settings, db_echo=db_echo)


async def shutdown_app() -> None:
    """Backward-compatible alias for shutdown_application()."""
    await shutdown_application()
