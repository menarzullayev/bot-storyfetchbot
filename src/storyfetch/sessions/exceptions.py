"""Session storage and encryption errors."""

from __future__ import annotations


class SessionStorageError(Exception):
    """Base error for session storage operations."""


class SessionEncryptionError(SessionStorageError):
    """Raised when session encryption fails."""


class SessionDecryptionError(SessionStorageError):
    """Raised when session decryption fails."""


class SessionNotFoundError(SessionStorageError):
    """Raised when a session record does not exist."""


class SessionAccessDeniedError(SessionStorageError):
    """Raised when a user does not own the requested session."""
