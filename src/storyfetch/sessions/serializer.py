"""Session string serialization — independent from client internals (STORY-22)."""

from __future__ import annotations

SERIALIZER_VERSION = 1


def serialize_session_string(raw_session: str) -> bytes:
    """Encode a raw Kurigram/Pyrogram session string for storage."""
    if not raw_session.strip():
        msg = "session string must not be empty"
        raise ValueError(msg)
    return raw_session.encode("utf-8")


def deserialize_session_string(payload: bytes) -> str:
    """Decode stored session bytes back to a raw session string."""
    if not payload:
        msg = "session payload must not be empty"
        raise ValueError(msg)
    return payload.decode("utf-8")
