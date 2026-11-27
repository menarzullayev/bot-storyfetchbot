"""Start welcome copy — HTML with section custom emojis."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from storyfetch.bot.emojis.catalog import tg_emoji_html


def build_start_welcome(
    t: Callable[..., str],
    *,
    name: str,
    is_returning: bool = False,
) -> str:
    """Welcome copy with stable branding structure.

    Only the greeting line changes for returning users.
    """
    also_supported = tg_emoji_html("also_supported")
    login = tg_emoji_html("login")
    greeting_key = "start-returning-greeting" if is_returning else "start-welcome-greeting"

    return "\n".join(
        [
            t(greeting_key, name=name),
            t("start-welcome-tagline"),
            "",
            f"{also_supported} {t('start-welcome-supported-heading')}",
            t("start-welcome-supported-items"),
            "",
            f"{login} {t('start-welcome-login-line')}",
        ]
    )


def resolve_start_message(
    t: Callable[..., str],
    *,
    key: str,
    name: str,
) -> str:
    if key in ("start-welcome", "start-returning"):
        return build_start_welcome(
            t,
            name=name,
            is_returning=(key == "start-returning"),
        )
    return t(key, name=name)
