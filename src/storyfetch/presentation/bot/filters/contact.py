"""Bot-specific filters."""

from __future__ import annotations

from aiogram.filters import Filter
from aiogram.types import Message


class ContactFilter(Filter):
    """Match messages that include a shared contact."""

    async def __call__(self, message: Message) -> bool:
        return message.contact is not None
