from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StatsQuery(BaseModel):
    source_id: str
    start: datetime
    end: datetime


class CountOut(BaseModel):
    bucket_ts: datetime
    source_id: str
    class_name: str
    event_type: str
    direction: Optional[str]
    count: int

    class Config:
        from_attributes = True
