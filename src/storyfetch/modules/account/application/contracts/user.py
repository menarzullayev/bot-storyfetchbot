"""User repository contract."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.account.domain.user import User, UserStatus


class UserRepository(Protocol):
    async def get_by_id(self, user_id: int) -> User | None: ...

    async def get_by_telegram_user_id(self, telegram_user_id: int) -> User | None: ...

    async def list_by_status(self, status: UserStatus, *, limit: int = 100) -> list[User]: ...

    async def add(self, user: User) -> User: ...

    async def save(self, user: User) -> User: ...
