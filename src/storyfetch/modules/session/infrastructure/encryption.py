"""Session encryption — Fernet authenticated encryption (STORY-23, ADR-033)."""

from __future__ import annotations

from base64 import urlsafe_b64encode
from hashlib import sha256

from cryptography.fernet import Fernet, InvalidToken

from storyfetch.modules.session.infrastructure.exceptions import (
    SessionDecryptionError,
    SessionEncryptionError,
)

ENCRYPTION_VERSION = "v1"


def derive_fernet_key(master_key: str) -> bytes:
    """Derive a URL-safe 32-byte Fernet key from the master encryption secret."""
    if not master_key:
        msg = "MASTER_ENCRYPTION_KEY is required"
        raise SessionEncryptionError(msg)
    digest = sha256(master_key.encode("utf-8")).digest()
    return urlsafe_b64encode(digest)


def encrypt_session(raw_session: str, master_key: str) -> str:
    """Encrypt a raw session string for database storage."""
    if not raw_session.strip():
        msg = "raw session string must not be empty"
        raise SessionEncryptionError(msg)
    try:
        fernet = Fernet(derive_fernet_key(master_key))
        payload = f"{ENCRYPTION_VERSION}:{raw_session}".encode()
        token = fernet.encrypt(payload).decode("ascii")
    except Exception as exc:
        msg = "failed to encrypt session"
        raise SessionEncryptionError(msg) from exc
    return f"enc:{ENCRYPTION_VERSION}:{token}"


def decrypt_session(encrypted_session: str, master_key: str) -> str:
    """Decrypt an encrypted session blob — raw string never leaves this boundary."""
    prefix = f"enc:{ENCRYPTION_VERSION}:"
    if not encrypted_session.startswith(prefix):
        msg = "unsupported or corrupted encrypted session format"
        raise SessionDecryptionError(msg)
    token = encrypted_session[len(prefix) :]
    try:
        fernet = Fernet(derive_fernet_key(master_key))
        decrypted = fernet.decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        msg = "invalid encryption key or corrupted session payload"
        raise SessionDecryptionError(msg) from exc
    except Exception as exc:
        msg = "failed to decrypt session"
        raise SessionDecryptionError(msg) from exc

    if not decrypted.startswith(f"{ENCRYPTION_VERSION}:"):
        msg = "decrypted payload has invalid version"
        raise SessionDecryptionError(msg)
    return decrypted[len(f"{ENCRYPTION_VERSION}:") :]
