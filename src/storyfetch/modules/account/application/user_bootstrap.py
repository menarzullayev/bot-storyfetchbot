"""User bootstrap service — ensure platform user exists on /start."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.account.domain.user_snapshot import TelegramUserSnapshot
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.i18n.telegram_locale import resolve_locale_from_telegram


def _apply_telegram_snapshot(user: User, snapshot: TelegramUserSnapshot, now: datetime) -> None:
    user.username = snapshot.username
    user.first_name = snapshot.first_name
    user.last_name = snapshot.last_name
    user.language_code = snapshot.language_code
    user.is_premium = snapshot.is_premium
    user.is_bot = snapshot.is_bot
    user.added_to_attachment_menu = snapshot.added_to_attachment_menu
    user.last_seen_at = now
    if snapshot.start_payload is not None:
        user.last_start_payload = snapshot.start_payload
        if user.first_start_payload is None:
            user.first_start_payload = snapshot.start_payload


class UserBootstrapService:
    """Create or update user profile from Telegram identity."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory

    async def ensure_user(
        self,
        snapshot: TelegramUserSnapshot,
        *,
        language: str | None = None,
    ) -> User:
        async with self._uow_factory() as uow:
            existing = await uow.users.get_by_telegram_user_id(snapshot.telegram_user_id)
            now = datetime.now(UTC)
            if existing is not None:
                _apply_telegram_snapshot(existing, snapshot, now)
                if language is not None:
                    existing.language = language
                existing.updated_at = now
                saved = await uow.users.save(existing)
                await uow.commit()
                return saved

            user = User(
                id=None,
                telegram_user_id=snapshot.telegram_user_id,
                username=snapshot.username,
                first_name=snapshot.first_name,
                last_name=snapshot.last_name,
                language=(
                    language
                    or resolve_locale_from_telegram(snapshot.language_code)
                    or self._settings.i18n.default_locale
                ),
                status=UserStatus.ACTIVE,
                created_at=now,
                updated_at=now,
                language_code=snapshot.language_code,
                is_premium=snapshot.is_premium,
                is_bot=snapshot.is_bot,
                added_to_attachment_menu=snapshot.added_to_attachment_menu,
                last_start_payload=snapshot.start_payload,
                first_start_payload=snapshot.start_payload,
                last_seen_at=now,
            )
            created = await uow.users.add(user)
            await uow.commit()
            return created

    async def set_language(self, *, telegram_user_id: int, language: str) -> User:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
            if user is None:
                msg = f"user {telegram_user_id} not found"
                raise LookupError(msg)
            user.language = language
            saved = await uow.users.save(user)
            await uow.commit()
            return saved

    async def get_by_telegram_user_id(self, telegram_user_id: int) -> User | None:
        async with self._uow_factory() as uow:
            return await uow.users.get_by_telegram_user_id(telegram_user_id)
