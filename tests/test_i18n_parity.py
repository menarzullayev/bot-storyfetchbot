"""Fluent: uz, ru and en define exactly the same message ids (0007.16)."""

from __future__ import annotations

from pathlib import Path

from fluent.syntax import FluentParser
from fluent.syntax import ast as fluent_ast

LOCALES = Path(__file__).resolve().parents[1] / "src/storyfetch/shared/i18n/locales"


def _message_ids(locale: str) -> set[str]:
    text = (LOCALES / locale / "main.ftl").read_text(encoding="utf-8")
    resource = FluentParser().parse(text)
    return {entry.id.name for entry in resource.body if isinstance(entry, fluent_ast.Message)}


def test_uz_ru_en_have_identical_message_ids() -> None:
    uz = _message_ids("uz")
    assert uz, "uz locale has no messages"
    assert _message_ids("ru") == uz
    assert _message_ids("en") == uz
