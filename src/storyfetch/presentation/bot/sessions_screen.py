"""Sessions section UI builders — Settings → Sessions (list / detail / remove-confirm)."""

from __future__ import annotations

from typing import Any

from storyfetch.modules.account.domain.account import format_member_since_date
from storyfetch.modules.session.application.sessions_screen import SessionDetail, SessionListItem
from storyfetch.modules.session.domain.session import SessionRiskTier, SessionStatus
from storyfetch.presentation.bot.emojis.catalog import tg_emoji_html
from storyfetch.presentation.bot.keyboards.common import (
    session_detail_keyboard,
    session_remove_confirm_keyboard,
    sessions_list_keyboard,
)
from storyfetch.shared.config.models import LocaleCode

_STATUS_KEYS: dict[SessionStatus, str] = {
    SessionStatus.ACTIVE: "session-status-active",
    SessionStatus.COOLDOWN: "session-status-cooldown",
    SessionStatus.DISABLED: "session-status-disabled",
    SessionStatus.INVALID: "session-status-invalid",
}

_RISK_TIER_KEYS: dict[SessionRiskTier, str] = {
    SessionRiskTier.TRUSTED: "session-risk-tier-trusted",
    SessionRiskTier.NORMAL: "session-risk-tier-normal",
    SessionRiskTier.QUARANTINE: "session-risk-tier-quarantine",
}


def _status_icon_key(status: SessionStatus) -> str:
    return "check" if status == SessionStatus.ACTIVE else "account-status-warning"


def build_sessions_list_text(t: Any, items: list[SessionListItem]) -> str:
    if not items:
        lock_icon = tg_emoji_html("account-session-locked")
        return "\n".join(
            [
                f"{tg_emoji_html('sessions')} {t('sessions-title')}",
                "",
                f"{lock_icon} {t('sessions-list-empty-heading')}",
                "",
                t("sessions-list-empty-tagline"),
                t("sessions-list-empty-items"),
            ]
        )
    return f"{tg_emoji_html('sessions')} {t('sessions-title')}\n\n{t('sessions-list-intro')}"


def build_sessions_list_markup(t: Any, items: list[SessionListItem]) -> Any:
    rows = [
        (
            item.session_id,
            t("sessions-list-item", index=item.session_id, status=t(_STATUS_KEYS[item.status])),
            _status_icon_key(item.status),
        )
        for item in items
    ]
    return sessions_list_keyboard(
        items=rows,
        add_label=t("button-add-session"),
        back_label=t("button-back"),
    )


def build_session_detail_text(t: Any, detail: SessionDetail, locale: LocaleCode | str) -> str:
    none_label = t("session-field-value-none")
    never_label = t("session-field-value-never")

    def _date_or_never(value: Any) -> str:
        return format_member_since_date(value, locale) if value is not None else never_label

    capabilities = ", ".join(detail.capabilities) if detail.capabilities else none_label
    health_score = f"{detail.health_score:.0f}" if detail.health_score is not None else none_label
    success_rate = (
        f"{detail.success_rate * 100:.0f}%" if detail.success_rate is not None else none_label
    )

    return "\n".join(
        [
            f"{tg_emoji_html('sessions')} {t('session-detail-title', index=detail.session_id)}",
            "",
            t("session-field-status"),
            f"{tg_emoji_html(_status_icon_key(detail.status))} {t(_STATUS_KEYS[detail.status])}",
            "",
            t("session-field-risk-tier"),
            t(_RISK_TIER_KEYS[detail.risk_tier]),
            "",
            t("session-field-capabilities"),
            capabilities,
            "",
            t("session-field-health-score"),
            health_score,
            "",
            t("session-field-success-rate"),
            success_rate,
            "",
            t("session-field-created-at"),
            format_member_since_date(detail.created_at, locale),
            "",
            t("session-field-last-used"),
            _date_or_never(detail.last_used_at),
            "",
            t("session-field-cooldown-until"),
            _date_or_never(detail.cooldown_until),
        ]
    )


def build_session_detail_markup(t: Any, *, session_id: int, status: SessionStatus) -> Any:
    return session_detail_keyboard(
        session_id=session_id,
        is_invalid=status == SessionStatus.INVALID,
        remove_label=t("button-remove-session"),
        reconnect_label=t("button-reconnect-session"),
        back_label=t("button-back"),
    )


def build_session_remove_confirm_text(t: Any, session_id: int) -> str:
    return "\n".join(
        [
            t("session-remove-confirm-title"),
            "",
            t("session-remove-confirm-text", index=session_id),
        ]
    )


def build_session_remove_confirm_markup(t: Any, session_id: int) -> Any:
    return session_remove_confirm_keyboard(
        session_id=session_id,
        confirm_label=t("session-remove-confirm-button"),
        cancel_label=t("session-remove-cancel-button"),
    )
