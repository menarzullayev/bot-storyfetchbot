"""Channel gate ORM model."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.db.base import Base
from storyfetch.db.types.columns import BigIntPK, TimestampMixin


class ChannelGateModel(Base, TimestampMixin):
    __tablename__ = "channel_gates"
    __table_args__ = (
        sa.UniqueConstraint("chat_username", name="uq_channel_gates_chat_username"),
        sa.Index("ix_channel_gates_enabled", "enabled"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    chat_id: Mapped[int | None] = mapped_column(sa.BigInteger(), nullable=True)
    chat_username: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    invite_url: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    title: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    enabled: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.true())
    sort_order: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default="0")


class RuntimeSettingModel(Base):
    __tablename__ = "runtime_settings"

    key: Mapped[str] = mapped_column(sa.String(64), primary_key=True)
    value: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("(CURRENT_TIMESTAMP)"),
    )
