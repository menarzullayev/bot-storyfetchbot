"""Monitoring settings from env (names only in .env.example; values never in git)."""

from __future__ import annotations

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class MonitoringSettings(BaseSettings):
    """Heartbeat, error tracking and the local health port. Empty key/DSN = that feature is off."""

    hc_ping_key: SecretStr | None = Field(default=None, validation_alias="HC_PING_KEY")
    hc_slug: str = Field(default="storyfetch-bot", validation_alias="HC_SLUG")
    sentry_dsn: SecretStr | None = Field(default=None, validation_alias="SENTRY_DSN")
    health_port: int = Field(default=8080, validation_alias="HEALTH_PORT", ge=1, le=65535)

    model_config = SettingsConfigDict(extra="ignore", case_sensitive=False)
