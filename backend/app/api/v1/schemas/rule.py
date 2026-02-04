from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class RuleCreate(BaseModel):
    id: str
    source_id: str
    rule_type: str
    config: dict
    enabled: bool = True


class RuleOut(BaseModel):
    id: str
    source_id: str
    rule_type: str
    config: dict
    enabled: bool

    class Config:
        from_attributes = True
