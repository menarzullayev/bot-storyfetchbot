"""Session ORM model — maps to domain/session.Session via repositories (STORY-7+)."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.session.domain.session import (
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, JSONCapabilities, TimestampMixin, str_enum


class SessionModel(Base, TimestampMixin):
    __tablename__ = "sessions"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name="fk_sessions_owner_user",
            ondelete="CASCADE",
        ),
        sa.Index("ix_sessions_status", "status"),
        sa.Index("ix_sessions_owner_type", "owner_type"),
        sa.Index("ix_sessions_risk_tier", "risk_tier"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    owner_type: Mapped[SessionOwnerType] = mapped_column(
        str_enum(SessionOwnerType),
        nullable=False,
    )
    owner_id: Mapped[int | None] = mapped_column(BigIntPK, nullable=True)
    encrypted_session: Mapped[str] = mapped_column(
        sa.Text(),
        nullable=False,
        doc="Encrypted session blob only — raw session strings forbidden (ADR-033).",
    )
    risk_tier: Mapped[SessionRiskTier] = mapped_column(
        str_enum(SessionRiskTier),
        nullable=False,
        server_default=SessionRiskTier.NORMAL,
    )
    # Python-side default: MySQL forbids a server default on JSON (see 0003).
    capabilities: Mapped[list[str]] = mapped_column(
        JSONCapabilities,
        nullable=False,
        default=list,
        server_default="[]",
    )
    status: Mapped[SessionStatus] = mapped_column(
        str_enum(SessionStatus),
        nullable=False,
        server_default=SessionStatus.ACTIVE,
    )
