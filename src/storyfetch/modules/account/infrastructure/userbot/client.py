"""Kurigram client wrapper — async MTProto user session (STORY-21, ADR-024).

Kurigram is installed as the ``Kurigram`` package but imported as ``pyrogram``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pyrogram import Client
    from pyrogram.types import SentCode, User


class UserbotClient(Protocol):
    """Minimal async interface used by services — no global client state."""

    async def connect(self) -> None: ...

    async def disconnect(self) -> None: ...

    @property
    def is_connected(self) -> bool: ...

    async def send_phone_number_code(self, phone_number: str) -> SentCode: ...

    async def sign_in(
        self,
        phone_number: str,
        phone_code_hash: str,
        phone_code: str,
    ) -> User | bool: ...

    async def check_password(self, password: str) -> bool: ...

    async def export_session_string(self) -> str: ...

    async def get_me(self) -> User | None: ...


def wrap_client(client: Client) -> UserbotClient:
    """Return the Kurigram client as a UserbotClient protocol instance."""
    return client  # type: ignore[return-value]  # shortcut: kurigram ships no type stubs for this, remove when they do
