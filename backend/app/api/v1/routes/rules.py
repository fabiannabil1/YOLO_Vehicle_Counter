from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db_session
from app.api.v1.schemas.rule import RuleCreate, RuleOut
from app.infrastructure.db.models import Rule
from app.infrastructure.db.repositories.rules import create_rule, delete_rule, list_rules

router = APIRouter()


@router.get("/{source_id}", response_model=list[RuleOut])
async def list_source_rules(source_id: str, session: AsyncSession = Depends(get_db_session)):
    return await list_rules(session, source_id)


@router.post("", response_model=RuleOut)
async def create_new_rule(payload: RuleCreate, session: AsyncSession = Depends(get_db_session)):
    if payload.rule_type not in {"line", "roi"}:
        raise HTTPException(status_code=400, detail="rule_type must be 'line' or 'roi'")
    rule = Rule(**payload.model_dump())
    return await create_rule(session, rule)


@router.delete("/{rule_id}")
async def remove_rule(rule_id: str, session: AsyncSession = Depends(get_db_session)):
    await delete_rule(session, rule_id)
    return {"status": "ok"}
