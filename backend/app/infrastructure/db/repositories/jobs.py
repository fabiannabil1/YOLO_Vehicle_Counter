from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Job


async def list_jobs(session: AsyncSession, source_id: str | None = None) -> list[Job]:
    stmt = select(Job)
    if source_id:
        stmt = stmt.where(Job.source_id == source_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_job(session: AsyncSession, job_id: str) -> Optional[Job]:
    result = await session.execute(select(Job).where(Job.id == job_id))
    return result.scalar_one_or_none()


async def create_job(session: AsyncSession, job: Job) -> Job:
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


async def update_job(session: AsyncSession, job_id: str, data: dict) -> Optional[Job]:
    data["updated_at"] = datetime.utcnow()
    await session.execute(update(Job).where(Job.id == job_id).values(**data))
    await session.commit()
    return await get_job(session, job_id)
