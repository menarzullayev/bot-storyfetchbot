"""Soft channel gate — block download/watch until subscribed."""

from __future__ import annotations

from typing import Any

from aiogram.types import InlineKeyboardMarkup, Message

from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate
from storyfetch.presentation.bot.keyboards.common import channel_gate_keyboard


async def ensure_channel_gate_access(message: Message, *, services: Any, t: Any) -> bool:
    """Return True when user may use download/watch actions."""
    if message.from_user is None or message.bot is None:
        return False

    result = await services.channel_gate.check_user_access(
        message.bot,
        message.from_user.id,
    )
    if result.allowed:
        return True

    await message.answer(
        t("channel-gate-blocked"),
        reply_markup=_gate_keyboard(result.missing_gates, join_label=t("button-join-channel")),
    )
    return False


def _gate_keyboard(gates: list[ChannelGate], *, join_label: str) -> InlineKeyboardMarkup:
    labels = {gate.id or 0: f"{join_label}: {gate.display_name}" for gate in gates}
    return channel_gate_keyboard(gates, labels=labels)
