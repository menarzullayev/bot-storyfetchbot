# storyfetch

Telegram media extraction bot: downloads stories, watches channels and users, and sends the media
back. Python 3.14, aiogram 3, Kurigram (userbot), SQLAlchemy 2 with Alembic.

## Layout

```
src/storyfetch/
  modules/<feature>/{domain,application,infrastructure}   # account, session, watch, story, target, ...
  presentation/bot/     # aiogram handlers, keyboards, middlewares
  runtime/              # bootstrap, container, bot wiring, workers, health, monitoring
  shared/               # config, db, logging, i18n (Fluent locales), monitoring
alembic/                # migrations
tests/                  # pytest; characterization tests pin behaviour before refactors
scripts/                # operator CLIs (not part of the bot process)
```

The layer rule is enforced by import-linter: `domain` never imports `application`,
`infrastructure` or `presentation`.

## Setup

```bash
uv sync --all-groups
cp .env.example .env        # fill in names you need; never commit .env
uv run alembic upgrade head # uses DATABASE_URL or the default SQLite path
uv run python -m storyfetch
```

## Checks

```bash
uv run ruff format --check . && uv run ruff check .
uv run mypy
uv run pytest -q
uv run lint-imports
uv run deptry .
```

## Operations

- `/health` (liveness), `/ready` (DB and a recent Telegram update), `/metrics` (Prometheus), all on
  `127.0.0.1:$HEALTH_PORT`.
- `HC_PING_KEY` (+ `HC_SLUG`) enables the Healthchecks heartbeat; `SENTRY_DSN` enables error tracking.
  Both are off when empty.

## Languages

Messages live in `src/storyfetch/shared/i18n/locales/<locale>/main.ftl`. uz, ru and en must define the
same message ids (checked by `tests/test_i18n_parity.py`).

## License

Proprietary. See [LICENSE](LICENSE). All rights reserved.
