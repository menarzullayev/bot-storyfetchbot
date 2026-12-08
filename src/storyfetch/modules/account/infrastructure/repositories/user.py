"""SQLAlchemy UserRepository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_user_to_model,
    user_to_domain,
    user_to_model,
)


class SQLAlchemyUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        row = await self._session.get(UserModel, user_id)
        return user_to_domain(row) if row is not None else None

    async def get_by_telegram_user_id(self, telegram_user_id: int) -> User | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.telegram_user_id == telegram_user_id)
        )
        row = result.scalar_one_or_none()
        return user_to_domain(row) if row is not None else None

    async def list_by_status(self, status: UserStatus, *, limit: int = 100) -> list[User]:
        result = await self._session.execute(
            select(UserModel).where(UserModel.status == status).limit(limit)
        )
        return [user_to_domain(row) for row in result.scalars()]

    async def add(self, user: User) -> User:
        require_new_entity(user.id, "user")
        row = await flush_new(self._session, user_to_model(user))
        await self._session.refresh(row)
        return user_to_domain(row)

    async def save(self, user: User) -> User:
        entity_id = require_existing_entity(user.id, "user")
        row = await require_row(self._session, UserModel, entity_id)
        apply_user_to_model(user, row)
        await self._session.flush()
        await self._session.refresh(row)
        return user_to_domain(row)
