"""Fluent i18n loader (ADR-023, STORY-20)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fluent.runtime import FluentLocalization, FluentResourceLoader, resolver

from storyfetch.shared.config.models import LocaleCode

# fluent.runtime 0.4.0 caps an argument at 2500 characters; longer ones render as {???}.
resolver.MAX_PART_LENGTH = 1_000_000
_LOCALES_DIR = Path(__file__).resolve().parent / "locales"
_RESOURCE_IDS = ["{locale}/main.ftl"]


@lru_cache(maxsize=1)
def available_locales() -> tuple[LocaleCode, ...]:
    """Read locale codes from `src/storyfetch/i18n/locales/*/main.ftl`."""
    if not _LOCALES_DIR.exists():
        return ()
    codes: list[str] = []
    for p in _LOCALES_DIR.iterdir():
        if not p.is_dir():
            continue
        main_ftl = p / "main.ftl"
        if main_ftl.is_file():
            codes.append(p.name)
    # stable order (useful for keyboard/tests)
    return tuple(sorted(set(codes)))


@lru_cache(maxsize=1)
def _resource_loader() -> FluentResourceLoader:
    return FluentResourceLoader(str(_LOCALES_DIR))


@lru_cache(maxsize=8)
def _load_localization(locale: LocaleCode) -> FluentLocalization:
    fallback = "en" if "en" in available_locales() else None
    chain: list[LocaleCode] = [locale]
    if fallback and fallback != locale:
        chain.append(fallback)
    locales = chain
    return FluentLocalization(locales, _RESOURCE_IDS, _resource_loader())


class I18n:
    """Resolve localized strings with Fluent fallback chain."""

    def __init__(self, default_locale: LocaleCode = "uz") -> None:
        self._default_locale = default_locale

    def t(self, key: str, locale: LocaleCode | str | None = None, **kwargs: object) -> str:
        loc = self._resolve_locale(locale)
        l10n = _load_localization(loc)
        value = l10n.format_value(key, kwargs)
        if value is None:
            return key
        return str(value)

    def _resolve_locale(self, locale: LocaleCode | str | None) -> LocaleCode:
        if locale is not None and str(locale) in available_locales():
            return locale
        return self._default_locale


def get_i18n(default_locale: LocaleCode = "uz") -> I18n:
    return I18n(default_locale=default_locale)
