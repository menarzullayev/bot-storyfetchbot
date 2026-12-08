"""Start/settings keyboard routing tests."""

from __future__ import annotations

from storyfetch.presentation.bot.emojis.catalog import emoji_icon_id
from storyfetch.presentation.bot.keyboards.common import (
    SETTINGS_ACCOUNT,
    SETTINGS_ACTIVITY,
    SETTINGS_BILLING,
    SETTINGS_DATA_MANAGEMENT,
    SETTINGS_DOWNLOADS,
    SETTINGS_LANGUAGE,
    SETTINGS_NOTIFICATIONS,
    SETTINGS_PLANS,
    SETTINGS_PREMIUM,
    SETTINGS_PRIVACY,
    SETTINGS_REFERRALS,
    SETTINGS_SERVICE_STATUS,
    SETTINGS_SESSIONS,
    SETTINGS_SUPPORT,
    SETTINGS_TIMEZONE,
    SETTINGS_USAGE,
    SETTINGS_WATCHES,
    START_BACK,
    START_HELP,
    START_SETTINGS,
    settings_keyboard,
    start_action_keyboard,
)


def test_start_keyboard_uses_settings_callback() -> None:
    kb = start_action_keyboard(
        private_stories_label="Access private stories",
        help_label="Help",
        settings_label="Settings",
        updates_label="Updates",
        updates_url="https://t.me/StoryFetch",
    )
    assert kb.inline_keyboard[0][0].callback_data == "start:login"
    assert kb.inline_keyboard[1][0].callback_data == START_HELP
    assert kb.inline_keyboard[1][1].callback_data == START_SETTINGS
    assert kb.inline_keyboard[1][1].icon_custom_emoji_id == emoji_icon_id("⚙️")


def test_settings_keyboard_callback_tree() -> None:
    kb = settings_keyboard(
        language_label="Language",
        account_label="Account",
        sessions_label="Sessions",
        watches_label="Watches",
        premium_label="Premium",
        notifications_label="Notifications",
        support_label="🆘 Support",
        downloads_label="Downloads",
        billing_label="Billing",
        referrals_label="Referrals",
        usage_label="Usage",
        privacy_label="Privacy",
        timezone_label="Timezone",
        service_status_label="Service Status",
        plans_label="Plans",
        activity_label="Activity",
        data_management_label="Data",
        back_label="Back",
    )
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert callbacks == [
        SETTINGS_LANGUAGE,
        SETTINGS_ACCOUNT,
        SETTINGS_SESSIONS,
        SETTINGS_WATCHES,
        SETTINGS_PREMIUM,
        SETTINGS_NOTIFICATIONS,
        SETTINGS_BILLING,
        SETTINGS_DOWNLOADS,
        SETTINGS_PLANS,
        SETTINGS_REFERRALS,
        SETTINGS_USAGE,
        SETTINGS_SERVICE_STATUS,
        SETTINGS_PRIVACY,
        SETTINGS_ACTIVITY,
        SETTINGS_TIMEZONE,
        SETTINGS_SUPPORT,
        SETTINGS_DATA_MANAGEMENT,
        START_BACK,
    ]
    # Spot checks: icons for Back + Support should be custom-emoji-based.
    assert kb.inline_keyboard[0][0].icon_custom_emoji_id is not None
    assert kb.inline_keyboard[-1][1].callback_data == START_BACK
    assert kb.inline_keyboard[-1][1].icon_custom_emoji_id == emoji_icon_id("⬅️")
    assert kb.inline_keyboard[-1][1].text == "Back"
    assert kb.inline_keyboard[-2][1].callback_data == SETTINGS_SUPPORT
    assert kb.inline_keyboard[-2][1].icon_custom_emoji_id == emoji_icon_id("❓")
    assert kb.inline_keyboard[-2][1].text == "🆘 Support"
