"""require_id: persisted ids pass through, a missing id fails loudly."""

from __future__ import annotations

import pytest

from storyfetch.shared.domain.ids import require_id


def test_require_id_returns_persisted_id() -> None:
    assert require_id(7, "user") == 7


def test_require_id_rejects_unsaved_entity() -> None:
    with pytest.raises(ValueError, match="user has no id"):
        require_id(None, "user")
