"""Single settings load entry point (ADR-026)."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import ValidationError

from storyfetch.shared.config.models import (
    AdminSettings,
    AppSettings,
    BotSettings,
    DatabaseSettings,
    DiagnosticsSettings,
    I18nSettings,
    SecuritySettings,
    Settings,
    StorageSettings,
    TelegramSettings,
    WatchSettings,
    WorkerSettings,
)
from storyfetch.shared.config.validators import validate_settings
from storyfetch.shared.exceptions import SettingsValidationError


def _resolve_env_file(env_file: Path | str | None) -> Path | None:
    if env_file is not None:
        path = Path(env_file)
        return path if path.is_file() else None

    override = os.environ.get("STORYFETCH_ENV_FILE")
    if override:
        path = Path(override)
        return path if path.is_file() else None

    default = Path(".env")
    return default if default.is_file() else None


def resolve_env_file_path(env_file: Path | str | None = None) -> Path:
    """`.env` fayl yo'li — mavjud bo'lmasa default `.env` (yaratiladi)."""
    resolved = _resolve_env_file(env_file)
    return resolved if resolved is not None else Path(".env")


def load_settings(*, env_file: Path | str | None = None) -> Settings:
    """Load, validate, and return application settings.

    Flow: .env / environment → Pydantic models → business validation → Settings.
    """
    resolved = _resolve_env_file(env_file)

    try:
        settings = Settings(
            app=AppSettings.from_env(resolved),
            bot=BotSettings.from_env(resolved),
            admin=AdminSettings.from_env(resolved),
            telegram=TelegramSettings.from_env(resolved),
            database=DatabaseSettings.from_env(resolved),
            storage=StorageSettings.from_env(resolved),
            security=SecuritySettings.from_env(resolved),
            worker=WorkerSettings.from_env(resolved),
            watch=WatchSettings.from_env(resolved),
            i18n=I18nSettings.from_env(resolved),
            diagnostics=DiagnosticsSettings.from_env(resolved),
        )
    except ValidationError as exc:
        raise SettingsValidationError(
            [f"{err['loc']}: {err['msg']}" for err in exc.errors()]
        ) from exc

    return validate_settings(settings)
