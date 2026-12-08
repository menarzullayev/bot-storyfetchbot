"""Session encryption tests (STORY-23)."""

from __future__ import annotations

import pytest

from storyfetch.modules.session.infrastructure.encryption import decrypt_session, encrypt_session
from storyfetch.modules.session.infrastructure.exceptions import (
    SessionDecryptionError,
    SessionEncryptionError,
)


@pytest.fixture
def master_key() -> str:
    return "01234567890123456789012345678901"


@pytest.fixture
def raw_session() -> str:
    return "1AQFakeSessionStringForTestsOnlyNotRealTelegramData=="


class TestSessionEncryption:
    def test_encrypt_decrypt_roundtrip(self, master_key: str, raw_session: str) -> None:
        encrypted = encrypt_session(raw_session, master_key)
        assert encrypted.startswith("enc:v1:")
        assert raw_session not in encrypted
        assert decrypt_session(encrypted, master_key) == raw_session

    def test_empty_session_rejected(self, master_key: str) -> None:
        with pytest.raises(SessionEncryptionError):
            encrypt_session("  ", master_key)

    def test_empty_master_key_rejected(self, raw_session: str) -> None:
        with pytest.raises(SessionEncryptionError):
            encrypt_session(raw_session, "")

    def test_invalid_master_key_fails_decrypt(self, raw_session: str, master_key: str) -> None:
        encrypted = encrypt_session(raw_session, master_key)
        with pytest.raises(SessionDecryptionError):
            decrypt_session(encrypted, "wrong-key-that-is-also-32-chars!!")

    def test_corrupted_payload_fails_decrypt(self, master_key: str) -> None:
        with pytest.raises(SessionDecryptionError):
            decrypt_session("enc:v1:not-valid-fernet-token", master_key)

    def test_unsupported_format_fails_decrypt(self, master_key: str) -> None:
        with pytest.raises(SessionDecryptionError):
            decrypt_session("plain:raw:session", master_key)
