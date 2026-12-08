"""SQLAlchemy channel gate repositories."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate
from storyfetch.modules.channel_gate.infrastructure.models.channel_gate import (
    ChannelGateModel,
    RuntimeSettingModel,
)
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_channel_gate_to_model,
    channel_gate_to_domain,
    channel_gate_to_model,
)


def _normalize_username(value: str) -> str:
    return value.strip().lstrip("@")


class SQLAlchemyChannelGateRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, gate_id: int) -> ChannelGate | None:
        row = await self._session.get(ChannelGateModel, gate_id)
        return channel_gate_to_domain(row) if row is not None else None

    async def get_by_username(self, chat_username: str) -> ChannelGate | None:
        username = _normalize_username(chat_username)
        result = await self._session.execute(
            select(ChannelGateModel).where(ChannelGateModel.chat_username == username)
        )
        row = result.scalar_one_or_none()
        return channel_gate_to_domain(row) if row is not None else None

    async def list_all(self) -> list[ChannelGate]:
        result = await self._session.execute(
            select(ChannelGateModel).order_by(
                ChannelGateModel.sort_order.asc(),
                ChannelGateModel.id.asc(),
            )
        )
        return [channel_gate_to_domain(row) for row in result.scalars()]

    async def list_enabled(self) -> list[ChannelGate]:
        result = await self._session.execute(
            select(ChannelGateModel)
            .where(ChannelGateModel.enabled.is_(True))
            .order_by(ChannelGateModel.sort_order.asc(), ChannelGateModel.id.asc())
        )
        return [channel_gate_to_domain(row) for row in result.scalars()]

    async def add(self, gate: ChannelGate) -> ChannelGate:
        require_new_entity(gate.id, "channel_gate")
        row = await flush_new(self._session, channel_gate_to_model(gate))
        await self._session.refresh(row)
        return channel_gate_to_domain(row)

    async def save(self, gate: ChannelGate) -> ChannelGate:
        entity_id = require_existing_entity(gate.id, "channel_gate")
        row = await require_row(self._session, ChannelGateModel, entity_id)
        apply_channel_gate_to_model(gate, row)
        await self._session.flush()
        await self._session.refresh(row)
        return channel_gate_to_domain(row)

    async def delete(self, gate_id: int) -> None:
        row = await require_row(self._session, ChannelGateModel, gate_id)
        await self._session.delete(row)
        await self._session.flush()


class SQLAlchemyRuntimeSettingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, key: str) -> str | None:
        row = await self._session.get(RuntimeSettingModel, key)
        return row.value if row is not None else None

    async def set(self, key: str, value: str) -> None:
        row = await self._session.get(RuntimeSettingModel, key)
        now = datetime.now(UTC)
        if row is None:
            self._session.add(RuntimeSettingModel(key=key, value=value, updated_at=now))
        else:
            row.value = value
            row.updated_at = now
        await self._session.flush()
