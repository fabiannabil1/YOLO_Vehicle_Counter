from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Source


async def list_sources(session: AsyncSession) -> List[Source]:
    result = await session.execute(select(Source))
    return list(result.scalars().all())


async def get_source(session: AsyncSession, source_id: str) -> Optional[Source]:
    result = await session.execute(select(Source).where(Source.id == source_id))
    return result.scalar_one_or_none()


async def create_source(session: AsyncSession, source: Source) -> Source:
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


async def update_source(session: AsyncSession, source_id: str, data: dict) -> Optional[Source]:
    data["updated_at"] = datetime.utcnow()
    await session.execute(update(Source).where(Source.id == source_id).values(**data))
    await session.commit()
    return await get_source(session, source_id)
