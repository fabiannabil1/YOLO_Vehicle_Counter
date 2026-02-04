from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import Rule


async def list_rules(session: AsyncSession, source_id: str) -> List[Rule]:
    result = await session.execute(select(Rule).where(Rule.source_id == source_id))
    return list(result.scalars().all())


async def create_rule(session: AsyncSession, rule: Rule) -> Rule:
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    return rule


async def delete_rule(session: AsyncSession, rule_id: str) -> None:
    result = await session.execute(select(Rule).where(Rule.id == rule_id))
    rule = result.scalar_one_or_none()
    if rule:
        await session.delete(rule)
        await session.commit()
