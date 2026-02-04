from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class JobStart(BaseModel):
    source_id: str


class JobOut(BaseModel):
    id: str
    source_id: str
    status: str
    last_seen_at: Optional[datetime]
    error: Optional[str]

    class Config:
        from_attributes = True
