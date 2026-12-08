"""Session storage manager — encrypt/decrypt + repository persistence (STORY-22/23)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from storyfetch.modules.session.domain.session import (
    DEFAULT_CAPABILITIES,
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.infrastructure.encryption import decrypt_session, encrypt_session
from storyfetch.modules.session.infrastructure.exceptions import (
    SessionAccessDeniedError,
    SessionNotFoundError,
)
from storyfetch.modules.session.infrastructure.storage import SessionStorage
from storyfetch.shared.config.models import Settings
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.logging import StructuredLogger, get_logger


class SessionStorageManager(SessionStorage):
    """Encrypts session strings before DB write; decrypts on read."""

    def __init__(
        self,
        settings: Settings,
        uow_factory: Callable[[], UnitOfWork],
        logger: StructuredLogger | None = None,
    ) -> None:
        self._settings = settings
        self._uow_factory = uow_factory
        self._logger = logger or get_logger("storyfetch.modules.session.infrastructure")

    async def store(
        self,
        *,
        owner_user_id: int,
        raw_session: str,
        capabilities: list[str] | None = None,
    ) -> Session:
        encrypted = encrypt_session(raw_session, self._settings.security.encryption_key)
        now = datetime.now(UTC)
        session = Session(
            id=None,
            owner_type=SessionOwnerType.USER,
            owner_id=owner_user_id,
            encrypted_session=encrypted,
            risk_tier=SessionRiskTier.NORMAL,
            capabilities=capabilities or list(DEFAULT_CAPABILITIES),
            status=SessionStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        async with self._uow_factory() as uow:
            stored = await uow.sessions.add(session)
            await uow.commit()
        return stored

    async def load(self, session_id: int) -> tuple[Session, str]:
        async with self._uow_factory() as uow:
            session = await uow.sessions.get_by_id(session_id)
        if session is None:
            msg = f"session {session_id} not found"
            raise SessionNotFoundError(msg)
        raw = decrypt_session(session.encrypted_session, self._settings.security.encryption_key)
        return session, raw

    async def delete(self, session_id: int, *, owner_user_id: int | None = None) -> Session:
        async with self._uow_factory() as uow:
            session = await uow.sessions.get_by_id(session_id)
            if session is None:
                msg = f"session {session_id} not found"
                raise SessionNotFoundError(msg)
            if owner_user_id is not None and (
                session.owner_type != SessionOwnerType.USER or session.owner_id != owner_user_id
            ):
                msg = "session does not belong to user"
                raise SessionAccessDeniedError(msg)
            session.delete()
            saved = await uow.sessions.save(session)
            await uow.commit()
        return saved

    async def update_encrypted(
        self,
        session: Session,
        raw_session: str,
    ) -> Session:
        """Replace encrypted blob for an existing session row."""
        session.encrypted_session = encrypt_session(
            raw_session,
            self._settings.security.encryption_key,
        )
        async with self._uow_factory() as uow:
            saved = await uow.sessions.save(session)
            await uow.commit()
        return saved
