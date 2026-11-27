"""Encrypted session storage abstraction (STORY-22/23)."""

from storyfetch.sessions.encryption import decrypt_session, encrypt_session
from storyfetch.sessions.exceptions import (
    SessionAccessDeniedError,
    SessionDecryptionError,
    SessionEncryptionError,
    SessionNotFoundError,
    SessionStorageError,
)
from storyfetch.sessions.manager import SessionStorageManager
from storyfetch.sessions.serializer import deserialize_session_string, serialize_session_string
from storyfetch.sessions.storage import SessionStorage

__all__ = [
    "SessionAccessDeniedError",
    "SessionDecryptionError",
    "SessionEncryptionError",
    "SessionNotFoundError",
    "SessionStorage",
    "SessionStorageError",
    "SessionStorageManager",
    "decrypt_session",
    "deserialize_session_string",
    "encrypt_session",
    "serialize_session_string",
]
