"""Database lifecycle — connect, health check, dispose."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from storyfetch.shared.db.engine import build_engine
from storyfetch.shared.db.session import build_session_factory
from storyfetch.shared.logging import EventNames, get_logger

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None

_logger = get_logger("storyfetch.shared.db")


def get_engine() -> AsyncEngine:
    """Return the process-wide async engine. Raises if not started."""
    if _engine is None:
        msg = "Database not initialized — call startup_database() first"
        raise RuntimeError(msg)
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return session factory — ADR-028: repositories only."""
    if _session_factory is None:
        msg = "Database not initialized — call startup_database() first"
        raise RuntimeError(msg)
    return _session_factory


def _ensure_sqlite_parent_dir(database_url: str) -> None:
    if not database_url.startswith("sqlite"):
        return
    if ":memory:" in database_url:
        return

    # sqlite+aiosqlite:///./data/storyfetch.shared.db → ./data
    raw_path = database_url.split("///", maxsplit=1)[-1]
    parent = Path(raw_path).expanduser().parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)


async def check_connection(engine: AsyncEngine | None = None) -> bool:
    """Run SELECT 1 health check against the database."""
    target = engine or get_engine()
    async with target.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return True


async def startup_database(database_url: str, *, echo: bool = False) -> None:
    """Initialize engine, session factory, and verify connectivity."""
    global _engine, _session_factory

    if _engine is not None:
        return

    _logger.info(event=EventNames.DB_CONNECT_STARTED, database_url=_redact_url(database_url))
    _ensure_sqlite_parent_dir(database_url)

    try:
        _engine = build_engine(database_url, echo=echo)
        _session_factory = build_session_factory(_engine)
        await check_connection(_engine)
    except Exception as exc:
        _engine = None
        _session_factory = None
        _logger.error(
            event=EventNames.DB_CONNECT_FAILED,
            error_type=type(exc).__name__,
            error=str(exc),
        )
        raise

    _logger.info(event=EventNames.DB_CONNECT_SUCCESS)
    _logger.info(event=EventNames.DB_HEALTH_CHECK_PASSED)


async def shutdown_database() -> None:
    """Dispose engine and release connection pool."""
    global _engine, _session_factory

    if _engine is None:
        return

    await _engine.dispose()
    _engine = None
    _session_factory = None
    _logger.info(event=EventNames.DB_DISPOSED)


def _redact_url(database_url: str) -> str:
    """Hide credentials in non-sqlite URLs for logs."""
    if database_url.startswith("sqlite"):
        return database_url
    if "@" not in database_url:
        return database_url
    scheme, rest = database_url.split("://", maxsplit=1)
    if "@" in rest:
        _, host_part = rest.rsplit("@", maxsplit=1)
        return f"{scheme}://***@{host_part}"
    return database_url
