"""Session storage interface — store/load/delete encrypted sessions (STORY-22)."""

from __future__ import annotations

from typing import Protocol

from storyfetch.modules.session.domain.session import Session


class SessionStorage(Protocol):
    """Persists encrypted session blobs via the repository layer."""

    async def store(
        self,
        *,
        owner_user_id: int,
        raw_session: str,
        capabilities: list[str] | None = None,
    ) -> Session: ...

    async def load(self, session_id: int) -> tuple[Session, str]: ...

    async def delete(self, session_id: int, *, owner_user_id: int | None = None) -> Session: ...
