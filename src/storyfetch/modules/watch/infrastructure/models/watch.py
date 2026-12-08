"""Watch ORM model — maps to domain/watch.Watch via repositories (STORY-7+)."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.watch.domain.watch import WatchStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, TimestampMixin, str_enum


class WatchModel(Base, TimestampMixin):
    __tablename__ = "watches"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_watches_user_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_id"],
            ["targets.id"],
            name="fk_watches_target_id",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("user_id", "target_id", name="uq_watches_user_id_target_id"),
        sa.Index("ix_watches_user_id", "user_id"),
        sa.Index("ix_watches_target_id", "target_id"),
        sa.Index("ix_watches_status", "status"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    target_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    last_notified_story_id: Mapped[int | None] = mapped_column(BigIntPK, nullable=True)
    status: Mapped[WatchStatus] = mapped_column(
        str_enum(WatchStatus),
        nullable=False,
        server_default=WatchStatus.ACTIVE,
    )
