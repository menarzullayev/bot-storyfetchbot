"""Admin channel gate management — /gate commands."""

from __future__ import annotations

from typing import Any

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from storyfetch.runtime.container import Container
from storyfetch.shared.config.models import Settings


def _is_admin(settings: Settings, telegram_user_id: int) -> bool:
    return telegram_user_id in settings.admin.root_admin_ids or telegram_user_id in (
        settings.admin.admin_ids
    )


def _format_gate_line(gate: Any) -> str:
    status = "on" if gate.enabled else "off"
    chat = f"@{gate.chat_username}"
    title = f" ({gate.title})" if gate.title else ""
    return f"#{gate.id} [{status}] {chat}{title}\n  {gate.invite_url}"


def create_gate_admin_router() -> Router:
    router = Router(name="gate_admin")

    @router.message(Command("gate"))
    async def cmd_gate(
        message: Message,
        command: CommandObject,
        container: Container,
        services: Any,
    ) -> None:
        if message.from_user is None or not _is_admin(container.settings, message.from_user.id):
            return

        args = (command.args or "").strip().split()
        sub = args[0].lower() if args else "status"
        gate_service = services.channel_gate

        if sub in {"status", "list"}:
            master = await gate_service.is_master_enabled()
            gates = await gate_service.list_all_gates()
            lines = [
                f"Channel gate master: {'ON' if master else 'OFF'}",
                f"Enforcement active: {await gate_service.is_enforcement_active()}",
                "",
            ]
            if gates:
                lines.extend(_format_gate_line(gate) for gate in gates)
            else:
                lines.append("(no channels configured)")
            lines.extend(
                [
                    "",
                    "Commands:",
                    "/gate on | /gate off",
                    "/gate add <@username> <invite_url> [title]",
                    "/gate enable <id> | /gate disable <id>",
                    "/gate remove <id>",
                ]
            )
            await message.answer("\n".join(lines))
            return

        if sub == "on":
            await gate_service.set_master_enabled(True)
            await message.answer("Channel gate master: ON")
            return

        if sub == "off":
            await gate_service.set_master_enabled(False)
            await message.answer("Channel gate master: OFF")
            return

        if sub == "add":
            if len(args) < 3:
                await message.answer("Usage: /gate add <@username> <invite_url> [title]")
                return
            username = args[1]
            invite_url = args[2]
            title = " ".join(args[3:]) if len(args) > 3 else None
            chat_id = None
            if message.bot is not None:
                try:
                    chat = await message.bot.get_chat(
                        username if username.startswith("@") else f"@{username}"
                    )
                    chat_id = chat.id
                except Exception:
                    chat_id = None
            gate = await gate_service.add_gate(
                chat_username=username,
                invite_url=invite_url,
                title=title,
                chat_id=chat_id,
            )
            await message.answer(f"Added gate #{gate.id}: @{gate.chat_username}")
            return

        if sub in {"enable", "disable"}:
            if len(args) < 2 or not args[1].isdigit():
                await message.answer(f"Usage: /gate {sub} <id>")
                return
            gate = await gate_service.set_gate_enabled(int(args[1]), enabled=sub == "enable")
            await message.answer(f"Gate #{gate.id} enabled={gate.enabled}")
            return

        if sub == "remove":
            if len(args) < 2 or not args[1].isdigit():
                await message.answer("Usage: /gate remove <id>")
                return
            await gate_service.remove_gate(int(args[1]))
            await message.answer(f"Removed gate #{args[1]}")
            return

        await message.answer("Unknown subcommand. Use /gate for help.")

    return router
