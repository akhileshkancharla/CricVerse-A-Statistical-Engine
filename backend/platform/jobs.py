from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import JobRun
from backend.platform.errors import NotFoundError


async def submit_job(session: AsyncSession, job_type: str, payload: dict) -> JobRun:
    job = JobRun(job_type=job_type, status="queued", payload=payload)
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


async def claim_next_job(session: AsyncSession) -> JobRun | None:
    result = await session.execute(select(JobRun).where(JobRun.status == "queued").order_by(JobRun.created_at).limit(1).with_for_update(skip_locked=True))
    job = result.scalar_one_or_none()
    if job:
        job.status, job.started_at, job.attempt = "running", datetime.now(timezone.utc), job.attempt + 1
        await session.commit()
    return job


async def finish_job(session: AsyncSession, job_id: UUID, error: str | None = None) -> JobRun:
    job = await session.get(JobRun, job_id)
    if not job:
        raise NotFoundError("Job not found")
    job.status, job.error, job.finished_at = ("failed" if error else "completed"), error, datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(job)
    return job
