from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Count


async def query_counts(
    session: AsyncSession,
    source_id: str,
    start: datetime,
    end: datetime,
) -> List[Count]:
    result = await session.execute(
        select(Count).where(
            Count.source_id == source_id,
            Count.bucket_ts >= start,
            Count.bucket_ts <= end,
        )
    )
    return list(result.scalars().all())
