"""Username lookup service — Telegram get_chat resolution (STORY-31)."""

from __future__ import annotations

from storyfetch.modules.account.infrastructure.userbot.manager import UserbotManager
from storyfetch.modules.session.application.session_selection import SessionSelectionService
from storyfetch.modules.session.infrastructure.capabilities import SessionCapability
from storyfetch.modules.target.application.contracts.resolver import ResolverError
from storyfetch.modules.target.application.contracts.types import UsernameLookupResult
from storyfetch.modules.target.domain.target import TargetEntityType
from storyfetch.shared.logging import EventNames, StructuredLogger, get_logger


class UsernameLookupService:
    """Resolves @username to canonical identity via Kurigram get_chat."""

    def __init__(
        self,
        session_selection: SessionSelectionService,
        userbot_manager: UserbotManager,
        logger: StructuredLogger | None = None,
    ) -> None:
        self._session_selection = session_selection
        self._userbot_manager = userbot_manager
        self._logger = logger or get_logger("storyfetch.modules.target.application.username_lookup")

    async def lookup(self, username: str) -> UsernameLookupResult:
        scored = await self._session_selection.select_for_capability(SessionCapability.PROFILE)
        if scored is None or scored.session.id is None:
            msg = "No active session available for username lookup"
            raise ResolverError(msg)

        session_id = scored.session.id
        client = self._userbot_manager.get_client(session_id)
        if client is None:
            msg = f"Session {session_id} client is not loaded"
            raise ResolverError(msg)
        if not client.is_connected:
            await self._userbot_manager.connect(session_id)

        try:
            chat = await client.get_chat(username)  # type: ignore[attr-defined]  # shortcut: kurigram ships no type stubs for this, remove when they do
        except Exception as exc:
            self._logger.error(
                event=EventNames.USERNAME_LOOKUP_FAILED,
                username=username,
                session_id=session_id,
                reason=str(exc),
            )
            msg = f"Username lookup failed for @{username}"
            raise ResolverError(msg) from exc

        chat_id = getattr(chat, "id", None)
        if chat_id is None:
            msg = f"Username lookup returned no id for @{username}"
            raise ResolverError(msg)

        resolved_username = getattr(chat, "username", None) or username
        title = (
            getattr(chat, "title", None) or getattr(chat, "first_name", None) or resolved_username
        )
        return UsernameLookupResult(
            telegram_user_id=int(chat_id),
            username=resolved_username,
            title=title,
            entity_type=self._entity_type_from_chat(chat),
        )

    def _entity_type_from_chat(self, chat: object) -> TargetEntityType:
        chat_type = str(getattr(chat, "type", "")).lower()
        if "channel" in chat_type:
            return TargetEntityType.TELEGRAM_CHANNEL
        if "group" in chat_type or "supergroup" in chat_type:
            return TargetEntityType.TELEGRAM_CHAT
        return TargetEntityType.TELEGRAM_USER
