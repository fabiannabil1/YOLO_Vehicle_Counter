from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db_session
from app.api.v1.schemas.stats import CountOut, StatsQuery
from app.infrastructure.db.repositories.stats import query_counts

router = APIRouter()


@router.post("/counts", response_model=list[CountOut])
async def get_counts(payload: StatsQuery, session: AsyncSession = Depends(get_db_session)):
    return await query_counts(session, payload.source_id, payload.start, payload.end)
