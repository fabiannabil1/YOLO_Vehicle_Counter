from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "info"

    database_url: str = "postgresql+asyncpg://yolo:yolo@localhost:5432/yolo"
    redis_url: str = "redis://localhost:6379/0"

    job_poll_interval_s: float = 2.0
    frame_jpeg_quality: int = 80
    max_frames_in_queue: int = 50

    model_path: str = "yolov8n.pt"
    model_device: str = "auto"
    model_conf: float = 0.3
    model_iou: float = 0.5
    model_classes: str = "car,bus,truck,motorcycle,person"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
