"""Alembic env — async engine, autogenerate, settings.database.url (ADR-029..031)."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection

import storyfetch.shared.db.registry  # noqa: F401 — register ORM models for autogenerate
from storyfetch.shared.config.loader import resolve_env_file_path
from storyfetch.shared.config.models import DatabaseSettings
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.engine import build_engine

config = context.config
if config.config_file_name is not None:
    # Keep the loggers of the app alive: the default disables every logger that exists already.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    x_args = context.get_x_argument(as_dictionary=True)
    if override := x_args.get("dburl"):
        return override
    # Migrations need only the DB URL (DATABASE_URL or the default), not the bot tokens.
    return DatabaseSettings.from_env(resolve_env_file_path()).url


def _configure(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
        compare_type=True,
    )


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def _do_run(connection: Connection) -> None:
    _configure(connection)
    with context.begin_transaction():
        context.run_migrations()


async def _run_async() -> None:
    engine = build_engine(_database_url())
    async with engine.connect() as conn:
        await conn.run_sync(_do_run)
    await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(_run_async())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
