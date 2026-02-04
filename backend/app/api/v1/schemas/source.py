from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class SourceCreate(BaseModel):
    id: str
    name: str
    type: str
    uri: str
    width: Optional[int] = None
    height: Optional[int] = None
    input_fps: Optional[float] = None
    target_fps: Optional[float] = None
    frame_skip: int = 0
    config: dict = Field(default_factory=dict)


class SourceUpdate(BaseModel):
    name: Optional[str] = None
    uri: Optional[str] = None
    enabled: Optional[bool] = None
    width: Optional[int] = None
    height: Optional[int] = None
    input_fps: Optional[float] = None
    target_fps: Optional[float] = None
    frame_skip: Optional[int] = None
    config: Optional[dict] = None


class SourceOut(BaseModel):
    id: str
    name: str
    type: str
    uri: str
    enabled: bool
    width: Optional[int]
    height: Optional[int]
    input_fps: Optional[float]
    target_fps: Optional[float]
    frame_skip: int
    config: dict

    class Config:
        from_attributes = True
