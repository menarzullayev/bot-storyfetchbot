"""Emoji catalog ORM models (alt -> [IDs] + default + ui_key overrides)."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import TimestampMixin


class EmojiAltIdModel(Base):
    """
    alt -> index -> icon_custom_emoji_id.

    We store sparse indexes; admin may fill index0 from pack1 and index1 from pack2, etc.
    """

    __tablename__ = "emoji_alt_ids"
    __table_args__ = (
        sa.PrimaryKeyConstraint("alt", "idx", name="pk_emoji_alt_ids_alt_idx"),
        sa.Index("ix_emoji_alt_ids_alt", "alt"),
        sa.Index("ix_emoji_alt_ids_idx", "idx"),
    )

    alt: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    idx: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    icon_custom_emoji_id: Mapped[str] = mapped_column(sa.String(32), nullable=False)


class EmojiAltDefaultIndexModel(Base):
    """alt -> defaultIndex chosen by admin."""

    __tablename__ = "emoji_alt_default_indexes"
    __table_args__ = (sa.Index("ix_emoji_alt_default_indexes_alt", "alt"),)

    alt: Mapped[str] = mapped_column(sa.String(64), primary_key=True)
    default_index: Mapped[int] = mapped_column(sa.Integer, nullable=False)


class EmojiUiKeyAltModel(Base, TimestampMixin):
    """ui_key -> alt mapping override (so one glyph can represent multiple UI sections)."""

    __tablename__ = "emoji_ui_key_alts"
    __table_args__ = (
        sa.PrimaryKeyConstraint("ui_key", name="pk_emoji_ui_key_alts_ui_key"),
        sa.Index("ix_emoji_ui_key_alts_alt", "alt"),
    )

    ui_key: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    alt: Mapped[str] = mapped_column(sa.String(64), nullable=False)
