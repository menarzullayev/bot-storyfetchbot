"""fluent.runtime 0.4.0 turns an argument longer than 2500 characters into `{???}`.

The limit is lifted where the bundles are built (storyfetch.shared.i18n.loader). This test fails
without it.
"""

from storyfetch.shared.i18n.loader import get_i18n


def test_six_thousand_character_argument_renders_complete() -> None:
    value = "ab" * 3000  # 6000 characters, above the library's 2500 default
    text = get_i18n().t("start-welcome-greeting", "en", name=value)
    assert value in text
    assert "{???}" not in text
