"""Kurigram client factory — creates in-memory async clients (STORY-21)."""

from __future__ import annotations

from pyrogram import Client

from storyfetch.modules.account.infrastructure.userbot.client import UserbotClient, wrap_client
from storyfetch.shared.config.models import Settings


class KurigramClientFactory:
    """Build Kurigram (pyrogram) clients — one instance per session, no globals."""

    def __init__(self, settings: Settings) -> None:
        self._api_id = settings.telegram.api_id
        self._api_hash = settings.telegram.api_hash

    def create(
        self,
        *,
        name: str,
        session_string: str | None = None,
        in_memory: bool = True,
        no_updates: bool = True,
    ) -> UserbotClient:
        client = Client(
            name=name,
            api_id=self._api_id,
            api_hash=self._api_hash,
            session_string=session_string,
            in_memory=in_memory,
            no_updates=no_updates,
        )
        return wrap_client(client)

    def create_login_client(self, *, name: str) -> UserbotClient:
        """Fresh in-memory client for the login handshake."""
        return self.create(name=name, session_string=None, in_memory=True, no_updates=True)
