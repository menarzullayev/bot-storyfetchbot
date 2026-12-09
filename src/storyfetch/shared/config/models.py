"""Pydantic settings models — env vars map here only (ADR-026)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from storyfetch import __version__

EnvName = Literal["dev", "staging", "prod"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", "RAW"]
# Locale codes are dynamic (100+ support). Keep runtime as plain strings.
LocaleCode = str


def _parse_int_list(value: object) -> list[int]:
    if value is None or value == "":
        return []
    if isinstance(value, int):
        return [value]
    if isinstance(value, list):
        return [int(item) for item in value]
    if isinstance(value, str):
        return [int(part.strip()) for part in value.split(",") if part.strip()]
    msg = f"Expected comma-separated integers, got {type(value).__name__}"
    raise TypeError(msg)


def _parse_str_list(value: object) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    msg = f"Expected comma-separated strings, got {type(value).__name__}"
    raise TypeError(msg)


class AppSettings(BaseSettings):
    name: str = Field(default="Story Fetch", validation_alias="APP_NAME")
    env: EnvName = Field(default="dev", validation_alias="APP_ENV")
    version: str = Field(default=__version__, validation_alias="APP_VERSION")
    log_level: LogLevel = Field(default="INFO", validation_alias="APP_LOG_LEVEL")
    # "json" everywhere; "console" only for local runs (0008.78). Validated in configure_logging.
    log_format: str = Field(default="json", validation_alias="LOG_FORMAT")

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class BotSettings(BaseSettings):
    token: str = Field(default="", validation_alias="MASTER_BOT_TOKEN")
    username: str = Field(default="StoryFetchBot", validation_alias="MASTER_BOT_USERNAME")
    bots_token: str = Field(default="", validation_alias="BOTS_TOKEN")
    updates_channel_url: str = Field(
        default="",
        validation_alias="BOT_UPDATES_CHANNEL_URL",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def extra_tokens(self) -> list[str]:
        return _parse_str_list(self.bots_token)

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class AdminSettings(BaseSettings):
    root_admins_ids: str = Field(default="", validation_alias="ROOT_ADMINS_IDS")
    admins_ids: str = Field(default="", validation_alias="ADMINS_IDS")
    support_admins_ids: str = Field(default="", validation_alias="SUPPORT_ADMINS_IDS")

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def root_admin_ids(self) -> list[int]:
        return _parse_int_list(self.root_admins_ids)

    @property
    def admin_ids(self) -> list[int]:
        return _parse_int_list(self.admins_ids)

    @property
    def support_admin_ids(self) -> list[int]:
        return _parse_int_list(self.support_admins_ids)

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class TelegramSettings(BaseSettings):
    api_id: int = Field(default=0, validation_alias="MASTER_TELEGRAM_API_ID")
    api_hash: str = Field(default="", validation_alias="MASTER_TELEGRAM_API_HASH")
    test_userbot_session_string: str = Field(
        default="",
        validation_alias="TEST_USERBOT_SESSION_STRING",
    )
    root_userbot_session_string: str = Field(
        default="",
        validation_alias="ROOT_USERBOT_SESSION_STRING",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class DatabaseSettings(BaseSettings):
    url: str = Field(
        default="sqlite+aiosqlite:///./data/storyfetch.db",
        validation_alias="DATABASE_URL",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class StorageSettings(BaseSettings):
    root: Path = Field(default=Path("./data"), validation_alias="STORAGE_ROOT")
    media_ttl_seconds: int = Field(
        default=86400,
        ge=60,
        validation_alias="MEDIA_TTL_SECONDS",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("root", mode="before")
    @classmethod
    def _parse_root(cls, value: object) -> Path:
        if isinstance(value, Path):
            return value
        if isinstance(value, str):
            return Path(value)
        msg = f"Expected path string, got {type(value).__name__}"
        raise TypeError(msg)

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class SecuritySettings(BaseSettings):
    encryption_key: str = Field(default="", validation_alias="MASTER_ENCRYPTION_KEY")

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class WorkerSettings(BaseSettings):
    max_job_retries: int = Field(default=3, ge=0, validation_alias="MAX_JOB_RETRIES")

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class WatchSettings(BaseSettings):
    min_check_interval_seconds: int = Field(
        default=300,
        ge=1,
        validation_alias="WATCH_MIN_CHECK_INTERVAL_SECONDS",
    )
    max_check_interval_seconds: int = Field(
        default=3600,
        ge=1,
        validation_alias="WATCH_MAX_CHECK_INTERVAL_SECONDS",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @model_validator(mode="after")
    def _check_interval_order(self) -> Self:
        if self.min_check_interval_seconds > self.max_check_interval_seconds:
            msg = "WATCH_MIN_CHECK_INTERVAL_SECONDS must be <= WATCH_MAX_CHECK_INTERVAL_SECONDS"
            raise ValueError(msg)
        return self

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class I18nSettings(BaseSettings):
    default_locale: LocaleCode = Field(default="uz", validation_alias="DEFAULT_LOCALE")

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class DiagnosticsSettings(BaseSettings):
    """E2E probe va bot-side Update capture."""

    e2e_capture_path: Path | None = Field(
        default=None,
        validation_alias="STORYFETCH_E2E_CAPTURE_PATH",
    )

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("e2e_capture_path", mode="before")
    @classmethod
    def _parse_optional_path(cls, value: object) -> Path | None:
        if value is None or value == "":
            return None
        if isinstance(value, Path):
            return value
        if isinstance(value, str):
            return Path(value)
        msg = f"Expected path string, got {type(value).__name__}"
        raise TypeError(msg)

    @classmethod
    def from_env(cls, env_file: Path | None) -> Self:
        return cls(_env_file=env_file)


class Settings:
    """Aggregate application settings — immutable after load."""

    __slots__ = (
        "admin",
        "app",
        "bot",
        "database",
        "diagnostics",
        "i18n",
        "security",
        "storage",
        "telegram",
        "watch",
        "worker",
    )

    def __init__(
        self,
        *,
        app: AppSettings,
        bot: BotSettings,
        admin: AdminSettings,
        telegram: TelegramSettings,
        database: DatabaseSettings,
        storage: StorageSettings,
        security: SecuritySettings,
        worker: WorkerSettings,
        watch: WatchSettings,
        i18n: I18nSettings,
        diagnostics: DiagnosticsSettings,
    ) -> None:
        self.app = app
        self.bot = bot
        self.admin = admin
        self.telegram = telegram
        self.database = database
        self.storage = storage
        self.security = security
        self.worker = worker
        self.watch = watch
        self.i18n = i18n
        self.diagnostics = diagnostics
