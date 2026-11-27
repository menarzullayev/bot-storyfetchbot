"""DB-portable column types and mixins."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

BigIntPK = sa.BigInteger().with_variant(sa.Integer, "sqlite")
TelegramUserId = sa.BigInteger
JSONCapabilities = sa.JSON().with_variant(sa.JSON(), "sqlite")
JSONPayload = sa.JSON().with_variant(sa.JSON(), "sqlite")


def str_enum(enum_cls: type, **kw: object) -> sa.Enum:
    """VARCHAR-backed enum — stores StrEnum values (e.g. ``active``), not names."""
    return sa.Enum(
        enum_cls,
        native_enum=False,
        values_callable=lambda members: [member.value for member in members],
        **kw,
    )


class TimestampMixin:
    """UTC timezone-aware timestamps — maps to TIMESTAMPTZ on PostgreSQL."""

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
        nullable=False,
    )
