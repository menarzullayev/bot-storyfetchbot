"""Channel gate service tests."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from aiogram.enums import ChatMemberStatus

from storyfetch.modules.channel_gate.application.channel_gate import ChannelGateService
from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate


def _gate(*, gate_id: int = 1, username: str = "news") -> ChannelGate:
    now = datetime.now(UTC)
    return ChannelGate(
        id=gate_id,
        chat_id=-100123,
        chat_username=username,
        invite_url=f"https://t.me/{username}",
        title=None,
        enabled=True,
        sort_order=0,
        created_at=now,
        updated_at=now,
    )


class _FakeRuntimeSettings:
    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self._values.get(key)

    async def set(self, key: str, value: str) -> None:
        self._values[key] = value


class _FakeChannelGates:
    def __init__(self, gates: list[ChannelGate]) -> None:
        self._gates = gates

    async def list_enabled(self) -> list[ChannelGate]:
        return [gate for gate in self._gates if gate.enabled]

    async def list_all(self) -> list[ChannelGate]:
        return list(self._gates)


class _FakeUow:
    def __init__(self, gates: list[ChannelGate]) -> None:
        self.runtime_settings = _FakeRuntimeSettings()
        self.channel_gates = _FakeChannelGates(gates)

    async def __aenter__(self) -> _FakeUow:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def commit(self) -> None:
        return None


def _service(gates: list[ChannelGate]) -> ChannelGateService:
    return ChannelGateService(cast(Any, lambda: _FakeUow(gates)))


@pytest.mark.asyncio
async def test_enforcement_inactive_when_master_off() -> None:
    service = _service([_gate()])
    assert await service.is_enforcement_active() is False


@pytest.mark.asyncio
async def test_enforcement_inactive_when_no_gates() -> None:
    service = _service([])
    await service.set_master_enabled(True)
    assert await service.is_enforcement_active() is False


@pytest.mark.asyncio
async def test_check_user_access_allows_subscribed_member() -> None:
    uow = _FakeUow([_gate()])
    service = ChannelGateService(cast(Any, lambda: uow))
    await service.set_master_enabled(True)

    bot = AsyncMock()
    bot.get_chat_member = AsyncMock(
        return_value=SimpleNamespace(status=ChatMemberStatus.MEMBER),
    )

    result = await service.check_user_access(bot, telegram_user_id=42)
    assert result.allowed is True
    assert result.missing_gates == []


@pytest.mark.asyncio
async def test_check_user_access_blocks_missing_membership() -> None:
    uow = _FakeUow([_gate()])
    service = ChannelGateService(cast(Any, lambda: uow))
    await service.set_master_enabled(True)

    bot = AsyncMock()
    bot.get_chat_member = AsyncMock(
        return_value=SimpleNamespace(status=ChatMemberStatus.LEFT),
    )

    result = await service.check_user_access(bot, telegram_user_id=42)
    assert result.allowed is False
    assert len(result.missing_gates) == 1


@pytest.mark.asyncio
async def test_set_master_enabled_persists_flag() -> None:
    uow = _FakeUow([])
    service = ChannelGateService(cast(Any, lambda: uow))
    await service.set_master_enabled(True)
    assert await service.is_master_enabled() is True
    await service.set_master_enabled(False)
    assert await service.is_master_enabled() is False
