"""In-memory login handshake state — transient, not persisted."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from storyfetch.userbot.client import UserbotClient


@dataclass(slots=True)
class LoginState:
    telegram_user_id: int
    user_id: int
    phone_number: str
    phone_code_hash: str
    client: UserbotClient
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class LoginStateStore:
    """Holds pending login clients keyed by Telegram user id."""

    def __init__(self, *, ttl_seconds: int = 600) -> None:
        self._states: dict[int, LoginState] = {}
        self._ttl = timedelta(seconds=ttl_seconds)

    def put(self, state: LoginState) -> None:
        self._purge_expired()
        self._states[state.telegram_user_id] = state

    def get(self, telegram_user_id: int) -> LoginState | None:
        self._purge_expired()
        return self._states.get(telegram_user_id)

    def pop(self, telegram_user_id: int) -> LoginState | None:
        self._purge_expired()
        return self._states.pop(telegram_user_id, None)

    def _purge_expired(self) -> None:
        now = datetime.now(UTC)
        expired = [
            key
            for key, state in self._states.items()
            if now - state.created_at > self._ttl
        ]
        for key in expired:
            del self._states[key]
