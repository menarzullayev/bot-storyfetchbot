"""Userbot client errors (STORY-21)."""

from __future__ import annotations


class UserbotError(Exception):
    """Base error for userbot operations."""


class UserbotConnectionError(UserbotError):
    """Raised when connect/disconnect fails."""


class UserbotValidationError(UserbotError):
    """Raised when session validation fails."""


class UserbotLoginError(UserbotError):
    """Raised during login flow failures."""


class UserbotTwoFactorRequired(UserbotLoginError):  # noqa: N818 - public name, kept (API)
    """Raised when 2FA password is required to complete login."""


class UserbotNotConnectedError(UserbotError):
    """Raised when an operation requires an active connection."""
