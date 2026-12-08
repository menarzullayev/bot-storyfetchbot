"""Channel gate service — mandatory subscriptions (soft gate)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from aiogram import Bot
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError

from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate
from storyfetch.shared.db.uow import UnitOfWork

MASTER_ENABLED_KEY = "channel_gate_master_enabled"

_SUBSCRIBED_STATUSES = frozenset(
    {
        ChatMemberStatus.CREATOR,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.RESTRICTED,
    }
)


@dataclass(slots=True)
class ChannelGateCheckResult:
    allowed: bool
    missing_gates: list[ChannelGate]


class ChannelGateService:
    """Runtime mandatory channel subscriptions for download/watch."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def is_master_enabled(self) -> bool:
        async with self._uow_factory() as uow:
            raw = await uow.runtime_settings.get(MASTER_ENABLED_KEY)
        return raw == "true"

    async def set_master_enabled(self, enabled: bool) -> None:
        async with self._uow_factory() as uow:
            await uow.runtime_settings.set(MASTER_ENABLED_KEY, "true" if enabled else "false")
            await uow.commit()

    async def is_enforcement_active(self) -> bool:
        if not await self.is_master_enabled():
            return False
        gates = await self.list_enabled_gates()
        return bool(gates)

    async def list_all_gates(self) -> list[ChannelGate]:
        async with self._uow_factory() as uow:
            return await uow.channel_gates.list_all()

    async def list_enabled_gates(self) -> list[ChannelGate]:
        async with self._uow_factory() as uow:
            return await uow.channel_gates.list_enabled()

    async def add_gate(
        self,
        *,
        chat_username: str,
        invite_url: str,
        title: str | None = None,
        chat_id: int | None = None,
        enabled: bool = True,
        sort_order: int = 0,
    ) -> ChannelGate:
        now = datetime.now(UTC)
        username = chat_username.strip().lstrip("@")
        gate = ChannelGate(
            id=None,
            chat_id=chat_id,
            chat_username=username,
            invite_url=invite_url.strip(),
            title=title,
            enabled=enabled,
            sort_order=sort_order,
            created_at=now,
            updated_at=now,
        )
        async with self._uow_factory() as uow:
            created = await uow.channel_gates.add(gate)
            await uow.commit()
            return created

    async def set_gate_enabled(self, gate_id: int, *, enabled: bool) -> ChannelGate:
        async with self._uow_factory() as uow:
            gate = await uow.channel_gates.get_by_id(gate_id)
            if gate is None:
                msg = f"channel_gate {gate_id} not found"
                raise ValueError(msg)
            gate.enabled = enabled
            gate.updated_at = datetime.now(UTC)
            saved = await uow.channel_gates.save(gate)
            await uow.commit()
            return saved

    async def remove_gate(self, gate_id: int) -> None:
        async with self._uow_factory() as uow:
            await uow.channel_gates.delete(gate_id)
            await uow.commit()

    async def resolve_chat_id(self, bot: Bot, gate: ChannelGate) -> int | None:
        if gate.chat_id is not None:
            return gate.chat_id
        try:
            chat = await bot.get_chat(f"@{gate.chat_username}")
        except TelegramAPIError:
            return None
        chat_id = chat.id
        gate.chat_id = chat_id
        gate.updated_at = datetime.now(UTC)
        async with self._uow_factory() as uow:
            if gate.id is not None:
                await uow.channel_gates.save(gate)
                await uow.commit()
        return chat_id

    async def check_user_access(self, bot: Bot, telegram_user_id: int) -> ChannelGateCheckResult:
        if not await self.is_enforcement_active():
            return ChannelGateCheckResult(allowed=True, missing_gates=[])

        gates = await self.list_enabled_gates()
        missing: list[ChannelGate] = []
        for gate in gates:
            if not await self._is_member(bot, gate, telegram_user_id):
                missing.append(gate)
        return ChannelGateCheckResult(allowed=not missing, missing_gates=missing)

    async def _is_member(self, bot: Bot, gate: ChannelGate, telegram_user_id: int) -> bool:
        chat_id = await self.resolve_chat_id(bot, gate)
        if chat_id is None:
            return False
        try:
            member = await bot.get_chat_member(chat_id, telegram_user_id)
        except TelegramAPIError:
            return False
        return member.status in _SUBSCRIBED_STATUSES
