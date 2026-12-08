"""Mandatory channel gate — soft subscription before download/watch."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class ChannelGate:
    id: int | None
    chat_id: int | None
    chat_username: str
    invite_url: str
    title: str | None
    enabled: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime

    @property
    def display_name(self) -> str:
        if self.title:
            return self.title
        username = self.chat_username.lstrip("@")
        return f"@{username}"
