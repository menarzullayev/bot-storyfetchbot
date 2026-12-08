"""Business validation for loaded settings."""

from __future__ import annotations

from storyfetch.shared.config.models import Settings
from storyfetch.shared.exceptions import SettingsValidationError

MIN_ENCRYPTION_KEY_LENGTH = 32


def validate_settings(settings: Settings) -> Settings:
    """Apply cross-field business rules. Raises SettingsValidationError on failure."""
    errors: list[str] = []

    if not settings.bot.token.strip():
        errors.append("MASTER_BOT_TOKEN is required")

    if not settings.bot.username.strip():
        errors.append("MASTER_BOT_USERNAME is required")

    if settings.telegram.api_id <= 0:
        errors.append("MASTER_TELEGRAM_API_ID is required and must be > 0")

    if not settings.telegram.api_hash.strip():
        errors.append("MASTER_TELEGRAM_API_HASH is required")

    if not settings.database.url.strip():
        errors.append("DATABASE_URL is required")

    encryption_key = settings.security.encryption_key
    if len(encryption_key) < MIN_ENCRYPTION_KEY_LENGTH:
        errors.append(
            f"MASTER_ENCRYPTION_KEY must be at least {MIN_ENCRYPTION_KEY_LENGTH} characters"
        )

    if settings.app.env == "prod":
        if settings.app.log_level == "RAW":
            errors.append("APP_LOG_LEVEL=RAW is not allowed when APP_ENV=prod")
        if not settings.admin.root_admin_ids:
            errors.append("ROOT_ADMINS_IDS is required when APP_ENV=prod")

    if errors:
        raise SettingsValidationError(errors)

    return settings
