"""Onboarding welcome + language picker builders (ADR-038/039)."""

from __future__ import annotations

from typing import Any

from storyfetch.bot.copy.welcome import resolve_start_message
from storyfetch.bot.emojis.catalog import tg_emoji_html
from storyfetch.bot.keyboards.common import (
    START_SETTINGS,
    language_keyboard_with_back,
    settings_keyboard,
    start_action_keyboard,
)
from storyfetch.config.models import LocaleCode
from storyfetch.core.container import Container
from storyfetch.i18n.loader import available_locales


def welcome_message_key(*, is_returning: bool) -> str:
    return "start-returning" if is_returning else "start-welcome"


def build_start_keyboard(t: Any, container: Container) -> Any:
    updates_url = container.settings.bot.updates_channel_url.strip()
    return start_action_keyboard(
        private_stories_label=t("button-access-private-stories"),
        help_label=t("button-help"),
        settings_label=t("button-settings"),
        updates_label=t("button-updates") if updates_url else None,
        updates_url=updates_url or None,
    )


def build_welcome_text(t: Any, *, name: str, is_returning: bool) -> str:
    return resolve_start_message(
        t,
        key=welcome_message_key(is_returning=is_returning),
        name=name,
    )


def build_language_picker_markup(
    t: Any,
    *,
    from_settings: bool = False,
    current_locale: LocaleCode | None = None,
) -> Any:
    locales = list(available_locales())

    def resolve_label(locale: LocaleCode) -> str:
        # Prefer native name key (for 100+ locales),
        # fallback to old `button-language-<locale>` keys.
        try:
            return str(t("language-native-name", locale=locale))
        except Exception:  # noqa: S110 - fall through to the next label key
            pass
        try:
            return str(t(f"button-language-{locale}", locale=locale))
        except Exception:
            # Ultimate fallback: show locale code.
            return str(locale)

    labels = {loc: resolve_label(loc) for loc in locales}
    if from_settings:
        return language_keyboard_with_back(
            labels=labels,
            current_locale=current_locale,
            back_callback=START_SETTINGS,
            back_label=t("button-back"),
        )
    return language_keyboard_with_back(
        labels=labels,
        current_locale=current_locale,
        back_callback=None,
        back_label=None,
    )


def build_language_picker_text(t: Any, *, current_locale: LocaleCode | None = None) -> str:
    if current_locale is not None:
        try:
            current_label = t("language-native-name", locale=current_locale)
        except Exception:
            current_label = t(f"button-language-{current_locale}")
        return f"{tg_emoji_html('language')} {t('language-current-prefix')} {current_label}"
    return f"{tg_emoji_html('language')} {t('language-prompt')}"


def build_settings_text(t: Any) -> str:
    return f"{tg_emoji_html('settings')} {t('settings-title')}"


def build_settings_markup(t: Any) -> Any:
    return settings_keyboard(
        language_label=t("button-language"),
        account_label=t("button-account"),
        sessions_label=t("button-sessions"),
        watches_label=t("button-watches"),
        premium_label=t("button-premium"),
        notifications_label=t("button-notifications"),
        support_label=t("button-support"),
        downloads_label=t("button-downloads"),
        billing_label=t("button-billing"),
        referrals_label=t("button-referrals"),
        usage_label=t("button-usage"),
        privacy_label=t("button-privacy"),
        timezone_label=t("button-timezone"),
        service_status_label=t("button-service-status"),
        plans_label=t("button-plans"),
        activity_label=t("button-activity"),
        data_management_label=t("button-data"),
        back_label=t("button-back"),
    )
