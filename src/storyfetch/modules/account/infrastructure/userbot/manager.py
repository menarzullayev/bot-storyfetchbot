"""Userbot lifecycle manager — connect, validate, restore (STORY-21)."""

from __future__ import annotations

from storyfetch.modules.account.infrastructure.userbot.client import UserbotClient
from storyfetch.modules.account.infrastructure.userbot.exceptions import (
    UserbotConnectionError,
    UserbotNotConnectedError,
)
from storyfetch.modules.account.infrastructure.userbot.factory import KurigramClientFactory
from storyfetch.modules.account.infrastructure.userbot.validators import (
    ValidationResult,
    validate_telegram_client,
)


class UserbotManager:
    """Manages Kurigram client instances — multi-session ready, no global client."""

    def __init__(self, factory: KurigramClientFactory) -> None:
        self._factory = factory
        self._clients: dict[int, UserbotClient] = {}

    def create_client(
        self,
        *,
        session_id: int,
        session_string: str | None = None,
    ) -> UserbotClient:
        client = self._factory.create(
            name=f"session_{session_id}",
            session_string=session_string,
        )
        self._clients[session_id] = client
        return client

    def create_login_client(self, *, login_key: int) -> UserbotClient:
        return self._factory.create_login_client(name=f"login_{login_key}")

    def get_client(self, session_id: int) -> UserbotClient | None:
        return self._clients.get(session_id)

    async def connect(self, session_id: int) -> UserbotClient:
        client = self._clients.get(session_id)
        if client is None:
            msg = f"no client registered for session {session_id}"
            raise UserbotNotConnectedError(msg)
        try:
            await client.connect()
        except Exception as exc:
            msg = f"failed to connect session {session_id}"
            raise UserbotConnectionError(msg) from exc
        return client

    async def disconnect(self, session_id: int) -> None:
        client = self._clients.pop(session_id, None)
        if client is None:
            return
        if client.is_connected:
            await client.disconnect()

    async def disconnect_all(self) -> None:
        for session_id in list(self._clients):
            await self.disconnect(session_id)

    async def validate(self, session_id: int) -> ValidationResult:
        client = self._clients.get(session_id)
        if client is None:
            msg = f"no client registered for session {session_id}"
            raise UserbotNotConnectedError(msg)
        return await validate_telegram_client(client)

    def remove_client(self, session_id: int) -> None:
        self._clients.pop(session_id, None)
