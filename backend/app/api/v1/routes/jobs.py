from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db_session
from app.api.v1.schemas.job import JobOut, JobStart
from app.infrastructure.db.models import Job
from app.infrastructure.db.repositories.jobs import create_job, get_job, list_jobs, update_job
from app.infrastructure.db.repositories.sources import get_source
from app.infrastructure.redis.client import get_redis
from app.infrastructure.redis.queues import publish_job_command

router = APIRouter()


@router.get("", response_model=list[JobOut])
async def list_all_jobs(
    source_id: str | None = None, session: AsyncSession = Depends(get_db_session)
):
    return await list_jobs(session, source_id=source_id)


@router.post("/start", response_model=JobOut)
async def start_job(payload: JobStart, session: AsyncSession = Depends(get_db_session)):
    source = await get_source(session, payload.source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    job = Job(id=uuid.uuid4().hex, source_id=payload.source_id, status="starting")
    job = await create_job(session, job)
    client = get_redis()
    await publish_job_command(client, job.id, "start")
    return job


@router.post("/{job_id}/stop", response_model=JobOut)
async def stop_job(job_id: str, session: AsyncSession = Depends(get_db_session)):
    job = await get_job(session, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    job = await update_job(session, job_id, {"status": "stopping"})
    client = get_redis()
    await publish_job_command(client, job_id, "stop")
    return job
