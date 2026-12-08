"""Shared repository helpers — not a base CRUD repository."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.shared.repos.exceptions import EntityNotFoundError, InvalidEntityError


async def flush_new[TModel](session: AsyncSession, row: TModel) -> TModel:
    session.add(row)
    await session.flush()
    return row


async def require_row[TModel](
    session: AsyncSession,
    model_cls: type[TModel],
    entity_id: int,
) -> TModel:
    row = await session.get(model_cls, entity_id)
    if row is None:
        msg = f"{model_cls.__name__} with id={entity_id} not found"
        raise EntityNotFoundError(msg)
    return row


def require_new_entity(entity_id: int | None, entity_name: str) -> None:
    if entity_id is not None:
        msg = f"Cannot add {entity_name} that already has an id"
        raise InvalidEntityError(msg)


def require_existing_entity(entity_id: int | None, entity_name: str) -> int:
    if entity_id is None:
        msg = f"Cannot save {entity_name} without an id"
        raise InvalidEntityError(msg)
    return entity_id
