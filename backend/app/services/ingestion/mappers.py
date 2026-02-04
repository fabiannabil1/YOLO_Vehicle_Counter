from __future__ import annotations

from app.infrastructure.db.models import Source
from app.services.ingestion.config import FFmpegConfig, ReconnectConfig, SourceConfig, SourceType


def source_config_from_model(source: Source) -> SourceConfig:
    cfg = source.config or {}
    reconnect_cfg = cfg.get("reconnect", {})
    ffmpeg_cfg = cfg.get("ffmpeg", {})
    return SourceConfig(
        source_id=source.id,
        type=SourceType(source.type),
        uri=source.uri,
        width=source.width,
        height=source.height,
        input_fps=source.input_fps,
        target_fps=source.target_fps,
        frame_skip=source.frame_skip,
        reconnect=ReconnectConfig(**reconnect_cfg),
        ffmpeg=FFmpegConfig(**ffmpeg_cfg),
    )
