"""Account section UI builders — Settings → Account."""

from __future__ import annotations

from typing import Any

from storyfetch.modules.account.domain.account import (
    ACCOUNT_SESSION_CONNECTED,
    ACCOUNT_SESSION_NOT_CONNECTED,
    ACCOUNT_STATUS_ACTIVE,
    AccountPlan,
    AccountSessionStatus,
    AccountSummary,
    format_member_since_date,
)
from storyfetch.presentation.bot.emojis.catalog import tg_emoji_html
from storyfetch.presentation.bot.keyboards.common import account_keyboard
from storyfetch.shared.config.models import LocaleCode


def build_account_text(
    t: Any,
    summary: AccountSummary,
    *,
    locale: LocaleCode | str,
) -> str:
    username_display = (
        f"@{summary.username.lstrip('@')}" if summary.username else t("account-username-missing")
    )
    is_premium = summary.plan == AccountPlan.PREMIUM
    plan_label = t("account-plan-premium") if is_premium else t("account-plan-free")
    plan_display = f"{tg_emoji_html('premium')} {plan_label}" if is_premium else plan_label

    session_connected = summary.session_status == AccountSessionStatus.CONNECTED
    session_key = ACCOUNT_SESSION_CONNECTED if session_connected else ACCOUNT_SESSION_NOT_CONNECTED
    session_icon_key = "account-session-unlocked" if session_connected else "account-session-locked"

    # Any non-"active" status (channel-gate-blocked, premium-expired, ...) reads as a warning.
    def _status_icon_key(key: str) -> str:
        return "check" if key == ACCOUNT_STATUS_ACTIVE else "account-status-warning"

    status_lines = [
        f"{tg_emoji_html(_status_icon_key(key))} {t(key)}" for key in summary.user_status_keys
    ]

    return "\n".join(
        [
            f"{tg_emoji_html('account')} {t('account-title')}",
            "",
            t("account-field-username"),
            f"{tg_emoji_html('account-username')} {username_display}",
            "",
            t("account-field-plan"),
            plan_display,
            "",
            t("account-field-status"),
            *status_lines,
            "",
            t("account-field-session"),
            f"{tg_emoji_html(session_icon_key)} {t(session_key)}",
            "",
            t("account-field-member-since"),
            (
                f"{tg_emoji_html('account-member-since')} "
                f"{format_member_since_date(summary.joined_at, locale)}"
            ),
            "",
            f"{tg_emoji_html('account-id')} {t('account-id-prefix')} {summary.telegram_user_id}",
        ]
    )


def build_account_markup(t: Any) -> Any:
    return account_keyboard(
        sessions_label=t("button-sessions"),
        premium_label=t("button-premium"),
        back_label=t("button-back"),
    )
