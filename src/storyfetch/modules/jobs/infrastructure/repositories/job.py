"""SQLAlchemy JobRepository."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus
from storyfetch.modules.jobs.infrastructure.models.job import JobModel
from storyfetch.shared.repos.sqlalchemy._helpers import (
    flush_new,
    require_existing_entity,
    require_new_entity,
    require_row,
)
from storyfetch.shared.repos.sqlalchemy.mappers import (
    apply_job_to_model,
    job_to_domain,
    job_to_model,
)


class SQLAlchemyJobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, job_id: int) -> Job | None:
        row = await self._session.get(JobModel, job_id)
        return job_to_domain(row) if row is not None else None

    async def find_due_jobs(
        self,
        queue: JobQueue,
        *,
        before: datetime,
        limit: int = 100,
    ) -> list[Job]:
        result = await self._session.execute(
            select(JobModel)
            .where(
                JobModel.queue == queue,
                JobModel.status == JobStatus.PENDING,
                or_(JobModel.scheduled_at.is_(None), JobModel.scheduled_at <= before),
            )
            .order_by(JobModel.scheduled_at.nulls_first(), JobModel.id)
            .limit(limit)
        )
        return [job_to_domain(row) for row in result.scalars()]

    async def list_by_status(
        self,
        queue: JobQueue,
        status: JobStatus,
        *,
        limit: int = 100,
    ) -> list[Job]:
        result = await self._session.execute(
            select(JobModel).where(JobModel.queue == queue, JobModel.status == status).limit(limit)
        )
        return [job_to_domain(row) for row in result.scalars()]

    async def add(self, job: Job) -> Job:
        require_new_entity(job.id, "job")
        row = await flush_new(self._session, job_to_model(job))
        await self._session.refresh(row)
        return job_to_domain(row)

    async def save(self, job: Job) -> Job:
        entity_id = require_existing_entity(job.id, "job")
        row = await require_row(self._session, JobModel, entity_id)
        apply_job_to_model(job, row)
        await self._session.flush()
        await self._session.refresh(row)
        return job_to_domain(row)
