"""Account read model — settings Account section aggregate."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from storyfetch.config.models import LocaleCode


class AccountPlan(StrEnum):
    FREE = "free"
    PREMIUM = "premium"


class AccountSessionStatus(StrEnum):
    CONNECTED = "connected"
    NOT_CONNECTED = "not_connected"


ACCOUNT_STATUS_ACTIVE = "account-status-active"
ACCOUNT_STATUS_CHANNEL_GATE_BLOCKED = "account-status-channel-gate-blocked"
ACCOUNT_STATUS_PREMIUM_EXPIRED = "account-status-premium-expired"

ACCOUNT_SESSION_CONNECTED = "account-session-connected"
ACCOUNT_SESSION_NOT_CONNECTED = "account-session-not-connected"

_MONTH_NAMES: dict[LocaleCode, tuple[str, ...]] = {
    "en": (
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ),
    "uz": (
        "yan",
        "fev",
        "mar",
        "apr",
        "may",
        "iyn",
        "iyl",
        "avg",
        "sen",
        "okt",
        "noy",
        "dek",
    ),
    "ru": (
        "янв",
        "фев",
        "мар",
        "апр",
        "май",
        "июн",
        "июл",
        "авг",
        "сен",
        "окт",
        "ноя",
        "дек",
    ),
    "tg": (
        "янв",
        "фев",
        "мар",
        "апр",
        "май",
        "июн",
        "июл",
        "авг",
        "сен",
        "окт",
        "ноя",
        "дек",
    ),
}


@dataclass(frozen=True, slots=True)
class AccountSummary:
    """Read-only account snapshot for the Settings → Account screen."""

    telegram_user_id: int
    username: str | None
    plan: AccountPlan
    joined_at: datetime
    user_status_keys: tuple[str, ...]
    session_status: AccountSessionStatus


def format_member_since_date(value: datetime, locale: LocaleCode | str) -> str:
    """Format ``users.created_at`` as a locale-aware human date (e.g. ``16 Jun 2026``)."""
    moment = value.astimezone(UTC)
    locale_key: LocaleCode = locale if locale in _MONTH_NAMES else "en"  # type: ignore[assignment]
    month = _MONTH_NAMES[locale_key][moment.month - 1]
    return f"{moment.day} {month} {moment.year}"
