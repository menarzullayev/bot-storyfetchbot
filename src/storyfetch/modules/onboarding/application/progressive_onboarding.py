"""Progressive onboarding — post-first-download Watch/Premium CTA (ADR-038)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.notification.application.contracts.notifier import TelegramNotifierProtocol
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.i18n.loader import I18n


class ProgressiveOnboardingService:
    """Send one-time follow-up after the user's first successful story download."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        notifier: TelegramNotifierProtocol,
        i18n: I18n,
    ) -> None:
        self._uow_factory = uow_factory
        self._notifier = notifier
        self._i18n = i18n

    async def maybe_notify_after_download(
        self,
        *,
        telegram_user_id: int,
        target_username: str | None,
    ) -> bool:
        """Record first download and send progressive CTA. Returns True if message was sent."""
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_telegram_user_id(telegram_user_id)
            if user is None:
                return False
            if user.first_download_at is not None:
                return False
            now = datetime.now(UTC)
            user.first_download_at = now
            user.updated_at = now
            await uow.users.save(user)
            await uow.commit()
            locale = user.language

        username = (target_username or "").lstrip("@")
        if not username:
            return False

        t = self._i18n.t
        base = t("progressive-first-download", locale=locale)
        lines = [ln.strip() for ln in base.splitlines() if ln.strip()]
        # Expect: [saved-line, watch-line, premium-line]
        if len(lines) >= 3:
            # Lazy import to avoid circular imports during app bootstrap/tests.
            from storyfetch.presentation.bot.emojis.catalog import tg_emoji_html

            text = "\n".join(
                [
                    lines[0],
                    f"{tg_emoji_html('watch')} {lines[1]}",
                    f"{tg_emoji_html('premium')} {lines[2]}",
                ]
            )
        else:
            text = base
        from storyfetch.presentation.bot.keyboards.common import progressive_onboarding_keyboard

        keyboard = progressive_onboarding_keyboard(
            watch_label=t("button-watch-account", locale=locale),
            premium_label=t("button-premium", locale=locale),
            target_username=username,
        )
        await self._notifier.send_message(
            telegram_user_id,
            text,
            reply_markup=keyboard,
        )
        return True
