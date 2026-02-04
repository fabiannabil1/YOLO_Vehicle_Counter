from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db_session
from app.api.v1.schemas.source import SourceCreate, SourceOut, SourceUpdate
from app.infrastructure.db.models import Source
from app.infrastructure.db.repositories.sources import create_source, get_source, list_sources, update_source

router = APIRouter()


@router.get("", response_model=list[SourceOut])
async def list_all_sources(session: AsyncSession = Depends(get_db_session)):
    return await list_sources(session)


@router.post("", response_model=SourceOut)
async def create_new_source(payload: SourceCreate, session: AsyncSession = Depends(get_db_session)):
    existing = await get_source(session, payload.id)
    if existing:
        raise HTTPException(status_code=409, detail="source already exists")
    source = Source(**payload.model_dump())
    return await create_source(session, source)


@router.get("/{source_id}", response_model=SourceOut)
async def get_one_source(source_id: str, session: AsyncSession = Depends(get_db_session)):
    source = await get_source(session, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    return source


@router.patch("/{source_id}", response_model=SourceOut)
async def update_one_source(
    source_id: str, payload: SourceUpdate, session: AsyncSession = Depends(get_db_session)
):
    source = await update_source(session, source_id, payload.model_dump(exclude_unset=True))
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    return source
