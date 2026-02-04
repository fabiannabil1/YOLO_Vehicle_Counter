from __future__ import annotations

import json
import logging
import threading
import time
from typing import Dict
from datetime import datetime

from redis import Redis

from app.core.config import get_settings
from app.infrastructure.db.models import Job, Source
from app.infrastructure.db.sync_database import get_session_factory
from app.infrastructure.redis.queues import JOBS_STREAM, frames_stream
from app.services.engine.frames import encode_frame
from app.services.ingestion.mappers import source_config_from_model
from app.services.ingestion.source import create_source

logger = logging.getLogger(__name__)


def _job_loop(job_id: str, source_id: str, redis_client: Redis, stop_event: threading.Event) -> None:
    settings = get_settings()
    session_factory = get_session_factory()
    last_heartbeat = 0.0
    with session_factory() as session:
        source = session.query(Source).filter(Source.id == source_id).one_or_none()
    if not source:
        logger.error("Source not found for job %s", job_id)
        return

    config = source_config_from_model(source)
    source_reader = create_source(config)
    stream_key = frames_stream(source_id)
    for frame in source_reader.frames():
        if stop_event.is_set():
            break
        now = time.time()
        if now - last_heartbeat > 5:
            with session_factory() as session:
                job = session.query(Job).filter(Job.id == job_id).one_or_none()
                if job:
                    job.last_seen_at = datetime.utcnow()
                    session.commit()
            last_heartbeat = now
        encoded = encode_frame(frame, jpeg_quality=settings.frame_jpeg_quality)
        fields = {
            "source_id": encoded.source_id,
            "frame_id": str(encoded.frame_id),
            "ts": str(encoded.ts),
            "width": str(encoded.width),
            "height": str(encoded.height),
            "data": encoded.data,
        }
        redis_client.xadd(stream_key, fields, maxlen=settings.max_frames_in_queue, approximate=True)


def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    redis_client = Redis.from_url(settings.redis_url)
    session_factory = get_session_factory()

    active: Dict[str, threading.Event] = {}
    threads: Dict[str, threading.Thread] = {}
    last_id = "0-0"

    while True:
        response = redis_client.xread({JOBS_STREAM: last_id}, block=5000, count=10)
        if not response:
            continue
        _, messages = response[0]
        for msg_id, fields in messages:
            last_id = msg_id.decode() if isinstance(msg_id, bytes) else msg_id
            job_raw = fields.get(b"job_id") or fields.get("job_id")
            action_raw = fields.get(b"action") or fields.get("action")
            job_id = job_raw.decode() if isinstance(job_raw, bytes) else (job_raw or "")
            action = action_raw.decode() if isinstance(action_raw, bytes) else (action_raw or "")

            if not job_id:
                continue

            with session_factory() as session:
                job = session.query(Job).filter(Job.id == job_id).one_or_none()
                if not job:
                    continue
                source_id = job.source_id

                if action == "start" and job_id not in active:
                    stop_event = threading.Event()
                    active[job_id] = stop_event
                    thread = threading.Thread(
                        target=_job_loop,
                        args=(job_id, source_id, redis_client, stop_event),
                        daemon=True,
                    )
                    threads[job_id] = thread
                    job.status = "running"
                    session.commit()
                    thread.start()
                    logger.info("Started ingestion job %s", job_id)

                if action == "stop" and job_id in active:
                    active[job_id].set()
                    threads[job_id].join(timeout=5)
                    del active[job_id]
                    del threads[job_id]
                    job.status = "stopped"
                    session.commit()
                    logger.info("Stopped ingestion job %s", job_id)

        time.sleep(0.1)


if __name__ == "__main__":
    main()
