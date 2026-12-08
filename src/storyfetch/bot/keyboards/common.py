"""Bot keyboard builders — styled buttons + custom emoji."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from storyfetch.bot.emojis.catalog import (
    ButtonStyle,
    build_inline_button,
    build_inline_url_button,
    ui_icon_id,
)
from storyfetch.config.models import LocaleCode
from storyfetch.domain.channel_gate import ChannelGate

START_LOGIN = "start:login"
START_WATCH = "start:watch"
START_HELP = "start:help"
START_SETTINGS = "start:settings"
START_BACK = "start:back"
SETTINGS_LANGUAGE = "settings:language"
SETTINGS_ACCOUNT = "settings:account"
SETTINGS_SESSIONS = "settings:sessions"
SETTINGS_WATCHES = "settings:watches"
SETTINGS_PREMIUM = "settings:premium"
SETTINGS_NOTIFICATIONS = "settings:notifications"
SETTINGS_SUPPORT = "settings:support"
SETTINGS_SUPPORT_FAQ = "settings:support:faq"
SETTINGS_SUPPORT_TELEGRAM = "settings:support:telegram"
SETTINGS_SUPPORT_TICKET = "settings:support:ticket"
SETTINGS_DOWNLOADS = "settings:downloads"
SETTINGS_BILLING = "settings:billing"
SETTINGS_REFERRALS = "settings:referrals"
SETTINGS_USAGE = "settings:usage"
SETTINGS_PRIVACY = "settings:privacy"
SETTINGS_TIMEZONE = "settings:timezone"
SETTINGS_SERVICE_STATUS = "settings:service_status"
SETTINGS_PLANS = "settings:plans"
SETTINGS_ACTIVITY = "settings:activity"
SETTINGS_DATA_MANAGEMENT = "settings:data_management"

PROGRESSIVE_WATCH_PREFIX = "progressive:watch:"
PROGRESSIVE_PREMIUM = "progressive:premium"

SESSIONS_LIST = "sessions:list"
SESSION_VIEW_PREFIX = "session:view:"
SESSION_REMOVE_PREFIX = "session:remove:"
SESSION_DELETE_PREFIX = "session:delete:"
SESSION_RECONNECT_PREFIX = "session:reconnect:"
SESSION_ADD = "session:add"


def progressive_watch_callback(username: str) -> str:
    """Build callback_data for post-download Watch CTA."""
    return f"{PROGRESSIVE_WATCH_PREFIX}{username.lstrip('@')}"


def session_view_callback(session_id: int) -> str:
    return f"{SESSION_VIEW_PREFIX}{session_id}"


def session_remove_callback(session_id: int) -> str:
    return f"{SESSION_REMOVE_PREFIX}{session_id}"


def session_delete_callback(session_id: int) -> str:
    return f"{SESSION_DELETE_PREFIX}{session_id}"


def session_reconnect_callback(session_id: int) -> str:
    return f"{SESSION_RECONNECT_PREFIX}{session_id}"


def parse_session_id(callback_data: str, prefix: str) -> int | None:
    """Strip ``prefix``, int() the remainder. None on malformed data — callback_data
    is client-controlled (stale/cached keyboards), never trust it blindly."""
    suffix = callback_data.removeprefix(prefix)
    return int(suffix) if suffix.isdigit() else None


def start_action_keyboard(
    *,
    private_stories_label: str,
    help_label: str,
    settings_label: str,
    updates_label: str | None = None,
    updates_url: str | None = None,
) -> InlineKeyboardMarkup:
    """Onboarding — private stories; help+settings; updates."""
    rows: list[list[InlineKeyboardButton]] = [
        [
            build_inline_button(
                private_stories_label,
                callback_data=START_LOGIN,
                ui_key="login",
            ),
        ],
        [
            build_inline_button(
                help_label,
                callback_data=START_HELP,
                ui_key="help",
            ),
            build_inline_button(
                settings_label,
                callback_data=START_SETTINGS,
                ui_key="settings",
            ),
        ],
    ]
    if updates_label and updates_url:
        rows.append(
            [
                build_inline_url_button(
                    updates_label,
                    url=updates_url,
                    ui_key="updates",
                ),
            ],
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_keyboard(
    *,
    language_label: str,
    account_label: str,
    sessions_label: str,
    watches_label: str,
    premium_label: str,
    notifications_label: str,
    support_label: str,
    downloads_label: str,
    billing_label: str,
    referrals_label: str,
    usage_label: str,
    privacy_label: str,
    timezone_label: str,
    service_status_label: str,
    plans_label: str,
    activity_label: str,
    data_management_label: str,
    back_label: str,
) -> InlineKeyboardMarkup:
    """Settings hub keyboard with stable callback routing."""

    def resolve_ui_key(section_ui_key: str) -> str:
        """
        Fallback: if custom icon for a section is missing,
        use the generic globe icon key.
        """
        return section_ui_key if ui_icon_id(section_ui_key) is not None else "language"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                build_inline_button(
                    language_label,
                    callback_data=SETTINGS_LANGUAGE,
                    ui_key="language",
                ),
                build_inline_button(
                    account_label,
                    callback_data=SETTINGS_ACCOUNT,
                    ui_key="account",
                ),
            ],
            [
                build_inline_button(
                    sessions_label,
                    callback_data=SETTINGS_SESSIONS,
                    ui_key="sessions",
                ),
                build_inline_button(
                    watches_label,
                    callback_data=SETTINGS_WATCHES,
                    ui_key="watch",
                ),
            ],
            [
                build_inline_button(
                    premium_label,
                    callback_data=SETTINGS_PREMIUM,
                    ui_key="premium",
                ),
                build_inline_button(
                    notifications_label,
                    callback_data=SETTINGS_NOTIFICATIONS,
                    ui_key="notifications",
                ),
            ],
            [
                build_inline_button(
                    billing_label,
                    callback_data=SETTINGS_BILLING,
                    ui_key=resolve_ui_key("billing"),
                ),
                build_inline_button(
                    downloads_label,
                    callback_data=SETTINGS_DOWNLOADS,
                    ui_key=resolve_ui_key("downloads"),
                ),
            ],
            [
                build_inline_button(
                    plans_label,
                    callback_data=SETTINGS_PLANS,
                    ui_key=resolve_ui_key("plans"),
                ),
                build_inline_button(
                    referrals_label,
                    callback_data=SETTINGS_REFERRALS,
                    ui_key=resolve_ui_key("referrals"),
                ),
            ],
            [
                build_inline_button(
                    usage_label,
                    callback_data=SETTINGS_USAGE,
                    ui_key=resolve_ui_key("usage"),
                ),
                build_inline_button(
                    service_status_label,
                    callback_data=SETTINGS_SERVICE_STATUS,
                    ui_key=resolve_ui_key("service_status"),
                ),
            ],
            [
                build_inline_button(
                    privacy_label,
                    callback_data=SETTINGS_PRIVACY,
                    ui_key=resolve_ui_key("privacy"),
                ),
                build_inline_button(
                    activity_label,
                    callback_data=SETTINGS_ACTIVITY,
                    ui_key=resolve_ui_key("activity"),
                ),
            ],
            [
                build_inline_button(
                    timezone_label,
                    callback_data=SETTINGS_TIMEZONE,
                    ui_key=resolve_ui_key("timezone"),
                ),
                build_inline_button(
                    support_label,
                    callback_data=SETTINGS_SUPPORT,
                    ui_key="help",
                ),
            ],
            [
                build_inline_button(
                    data_management_label,
                    callback_data=SETTINGS_DATA_MANAGEMENT,
                    ui_key=resolve_ui_key("data"),
                ),
                build_inline_button(
                    back_label,
                    callback_data=START_BACK,
                    ui_key="back",
                ),
            ],
        ]
    )


def account_keyboard(
    *,
    sessions_label: str,
    premium_label: str,
    back_label: str,
) -> InlineKeyboardMarkup:
    """Account section — Sessions + Premium shortcuts, then back to Settings hub."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                build_inline_button(
                    sessions_label,
                    callback_data=SETTINGS_SESSIONS,
                    ui_key="sessions",
                ),
                build_inline_button(
                    premium_label,
                    callback_data=SETTINGS_PREMIUM,
                    ui_key="premium",
                ),
            ],
            [
                build_inline_button(
                    back_label,
                    callback_data=START_SETTINGS,
                    ui_key="back",
                ),
            ],
        ]
    )


def sessions_list_keyboard(
    *,
    items: list[tuple[int, str, str]],
    add_label: str,
    back_label: str,
) -> InlineKeyboardMarkup:
    """Sessions list — one row per session (tap → detail), then Add + Back.

    ``items`` is ``(session_id, row_label, ui_key)`` — ``ui_key`` lets each row
    show its own status icon (e.g. check vs warning) without a separate lookup.
    """
    rows = [
        [build_inline_button(label, callback_data=session_view_callback(session_id), ui_key=ui_key)]
        for session_id, label, ui_key in items
    ]
    rows.append([build_inline_button(add_label, callback_data=SESSION_ADD, ui_key="login")])
    rows.append([build_inline_button(back_label, callback_data=START_SETTINGS, ui_key="back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def session_detail_keyboard(
    *,
    session_id: int,
    is_invalid: bool,
    remove_label: str,
    reconnect_label: str,
    back_label: str,
) -> InlineKeyboardMarkup:
    """Single session detail — Reconnect (only if INVALID), Remove, Back to list."""
    rows: list[list[InlineKeyboardButton]] = []
    if is_invalid:
        rows.append(
            [
                build_inline_button(
                    reconnect_label,
                    callback_data=session_reconnect_callback(session_id),
                    ui_key="login",
                ),
            ]
        )
    rows.append(
        [
            build_inline_button(
                remove_label,
                callback_data=session_remove_callback(session_id),
                ui_key="session-remove",
            ),
        ]
    )
    rows.append([build_inline_button(back_label, callback_data=SESSIONS_LIST, ui_key="back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def session_remove_confirm_keyboard(
    *,
    session_id: int,
    confirm_label: str,
    cancel_label: str,
) -> InlineKeyboardMarkup:
    """Yes/No before actually deleting a session."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                build_inline_button(
                    confirm_label,
                    callback_data=session_delete_callback(session_id),
                    ui_key="session-remove",
                    style="danger",
                ),
                build_inline_button(
                    cancel_label,
                    callback_data=session_view_callback(session_id),
                    ui_key="back",
                ),
            ],
        ]
    )


def progressive_onboarding_keyboard(
    *,
    watch_label: str,
    premium_label: str,
    target_username: str,
) -> InlineKeyboardMarkup:
    """Inline keyboard after first successful story download."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                build_inline_button(
                    watch_label,
                    callback_data=progressive_watch_callback(target_username),
                    ui_key="watch",
                ),
            ],
            [
                build_inline_button(
                    premium_label,
                    callback_data=PROGRESSIVE_PREMIUM,
                    ui_key="premium",
                ),
            ],
        ],
    )


def channel_gate_keyboard(
    gates: list[ChannelGate],
    *,
    labels: dict[int, str],
) -> InlineKeyboardMarkup:
    rows = []
    for gate in gates:
        if gate.id is None:
            continue
        rows.append(
            [
                build_inline_url_button(
                    labels.get(gate.id, gate.display_name),
                    url=gate.invite_url,
                    ui_key="updates",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def language_keyboard(labels: dict[LocaleCode, str]) -> InlineKeyboardMarkup:
    return language_keyboard_with_back(
        labels=labels,
        current_locale=None,
        back_callback=None,
        back_label=None,
    )


def language_keyboard_with_back(
    *,
    labels: dict[LocaleCode, str],
    current_locale: LocaleCode | None,
    back_callback: str | None,
    back_label: str | None,
) -> InlineKeyboardMarkup:
    def language_button_style(locale: LocaleCode) -> ButtonStyle | None:
        # Selected => highlight using button style (no extra custom icon).
        if current_locale is not None and current_locale == locale:
            return "primary"
        return None

    # Deterministic order for UX: core (uz/ru/en) first, then others sorted.
    locale_order: list[LocaleCode] = [loc for loc in ("uz", "ru", "en") if loc in labels]
    locale_order.extend(sorted([loc for loc in labels if loc not in locale_order]))

    rows = [
        [
            build_inline_button(
                labels[loc],
                callback_data=f"lang:{loc}",
                # If locale flag is missing in ui_emojis.json, fall back to globe.
                ui_key=loc if ui_icon_id(str(loc)) is not None else "language",
                style=language_button_style(loc),
            ),
        ]
        for loc in locale_order
    ]
    if back_callback and back_label:
        rows.append([build_inline_button(back_label, callback_data=back_callback, ui_key="back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def support_menu_keyboard(
    *,
    faq_label: str,
    telegram_label: str,
    ticket_label: str,
    back_callback: str,
    back_label: str,
) -> InlineKeyboardMarkup:
    """Support submenu keyboard (FAQ / Telegram / Ticket + Back)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [build_inline_button(faq_label, callback_data=SETTINGS_SUPPORT_FAQ, ui_key="help")],
            [build_inline_button(telegram_label, callback_data=SETTINGS_SUPPORT_TELEGRAM)],
            [build_inline_button(ticket_label, callback_data=SETTINGS_SUPPORT_TICKET)],
            [build_inline_button(back_label, callback_data=back_callback, ui_key="back")],
        ]
    )


def contact_keyboard(label: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=label, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()
