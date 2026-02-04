from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    RTSP = "rtsp"
    HLS = "hls"
    FILE = "file"
    WEBCAM = "webcam"


class ReconnectConfig(BaseModel):
    enabled: bool = True
    max_retries: int = 0
    base_delay_s: float = 1.0
    max_delay_s: float = 10.0


class FFmpegConfig(BaseModel):
    rtsp_transport: str = "tcp"
    timeout_s: int = 10
    extra_args: list[str] = Field(default_factory=list)


class SourceConfig(BaseModel):
    source_id: str
    type: SourceType
    uri: str
    width: Optional[int] = None
    height: Optional[int] = None
    input_fps: Optional[float] = None
    target_fps: Optional[float] = None
    frame_skip: int = 0
    reconnect: ReconnectConfig = Field(default_factory=ReconnectConfig)
    ffmpeg: FFmpegConfig = Field(default_factory=FFmpegConfig)
