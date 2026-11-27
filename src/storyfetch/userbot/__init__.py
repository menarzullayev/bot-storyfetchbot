"""Telegram MTProto userbot layer — Kurigram (STORY-21, ADR-024)."""

from storyfetch.userbot.client import UserbotClient
from storyfetch.userbot.exceptions import (
    UserbotConnectionError,
    UserbotError,
    UserbotLoginError,
    UserbotNotConnectedError,
    UserbotTwoFactorRequired,
    UserbotValidationError,
)
from storyfetch.userbot.factory import KurigramClientFactory
from storyfetch.userbot.manager import UserbotManager
from storyfetch.userbot.validators import ValidationFailureReason, ValidationResult

__all__ = [
    "KurigramClientFactory",
    "UserbotClient",
    "UserbotConnectionError",
    "UserbotError",
    "UserbotLoginError",
    "UserbotManager",
    "UserbotNotConnectedError",
    "UserbotTwoFactorRequired",
    "UserbotValidationError",
    "ValidationFailureReason",
    "ValidationResult",
]
