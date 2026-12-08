"""Job repository contract."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from storyfetch.modules.jobs.domain.job import Job, JobQueue, JobStatus


class JobRepository(Protocol):
    async def get_by_id(self, job_id: int) -> Job | None: ...

    async def find_due_jobs(
        self,
        queue: JobQueue,
        *,
        before: datetime,
        limit: int = 100,
    ) -> list[Job]: ...

    async def list_by_status(
        self,
        queue: JobQueue,
        status: JobStatus,
        *,
        limit: int = 100,
    ) -> list[Job]: ...

    async def add(self, job: Job) -> Job: ...

    async def save(self, job: Job) -> Job: ...
