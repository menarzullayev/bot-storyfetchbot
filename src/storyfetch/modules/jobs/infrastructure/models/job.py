"""Job ORM model — maps to domain/job.Job via repositories (STORY-7+)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from storyfetch.modules.jobs.domain.job import JobQueue, JobStatus
from storyfetch.shared.db.base import Base
from storyfetch.shared.db.types.columns import BigIntPK, JSONPayload, TimestampMixin, str_enum


class JobModel(Base, TimestampMixin):
    __tablename__ = "jobs"
    __table_args__ = (
        sa.Index("ix_jobs_queue", "queue"),
        sa.Index("ix_jobs_status", "status"),
        sa.Index("ix_jobs_scheduled_at", "scheduled_at"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    queue: Mapped[JobQueue] = mapped_column(str_enum(JobQueue), nullable=False)
    type: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONPayload,
        nullable=False,
        default=dict,
        server_default="{}",
        doc="Opaque JSON — workers interpret; Job aggregate does not (ADR-041).",
    )
    status: Mapped[JobStatus] = mapped_column(
        str_enum(JobStatus),
        nullable=False,
        server_default=JobStatus.PENDING,
    )
    attempts: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default="0")
    max_attempts: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default="3")
    scheduled_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=True,
    )
