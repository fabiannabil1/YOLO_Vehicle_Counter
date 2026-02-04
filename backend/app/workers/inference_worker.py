from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime
from typing import Dict, List

from redis import Redis

from app.core.config import get_settings
from app.infrastructure.db.models import Job, Rule
from app.infrastructure.db.sync_database import get_session_factory
from app.infrastructure.redis.queues import EVENTS_STREAM, LIVE_CHANNEL, JOBS_STREAM, frames_stream
from app.services.counting.counter import CountingEngine, LineRule, RoiRule
from app.services.engine.frames import EncodedFrame, decode_frame
from app.services.inference.detector import YoloV8Detector
from app.services.tracking.byte_tracker import ByteTrackWrapper

logger = logging.getLogger(__name__)


def _load_rules(session, source_id: str) -> CountingEngine:
    rules = session.query(Rule).filter(Rule.source_id == source_id, Rule.enabled.is_(True)).all()
    line_rules: List[LineRule] = []
    roi_rules: List[RoiRule] = []
    for rule in rules:
        if rule.rule_type == "line":
            line_rules.append(
                LineRule(
                    rule_id=rule.id,
                    p1=tuple(rule.config.get("p1")),
                    p2=tuple(rule.config.get("p2")),
                    classes=set(rule.config.get("classes", [])) or None,
                )
            )
        if rule.rule_type == "roi":
            roi_rules.append(
                RoiRule(
                    rule_id=rule.id,
                    polygon=[tuple(p) for p in rule.config.get("polygon", [])],
                    classes=set(rule.config.get("classes", [])) or None,
                )
            )
    return CountingEngine(line_rules=line_rules, roi_rules=roi_rules)


def _field(fields: dict, name: str) -> bytes:
    if name in fields:
        return fields[name]
    key = name.encode()
    if key in fields:
        return fields[key]
    raise KeyError(name)


def _decode(fields: dict) -> EncodedFrame:
    return EncodedFrame(
        source_id=_field(fields, "source_id").decode(),
        frame_id=int(_field(fields, "frame_id").decode()),
        ts=float(_field(fields, "ts").decode()),
        width=int(_field(fields, "width").decode()),
        height=int(_field(fields, "height").decode()),
        data=_field(fields, "data"),
    )


def _job_loop(job_id: str, source_id: str, redis_client: Redis, stop_event: threading.Event) -> None:
    settings = get_settings()
    session_factory = get_session_factory()
    last_heartbeat = 0.0

    model_classes = [c.strip() for c in settings.model_classes.split(",") if c.strip()]
    detector = YoloV8Detector(
        model_path=settings.model_path,
        device=settings.model_device,
        conf=settings.model_conf,
        iou=settings.model_iou,
        class_filter=model_classes,
    )
    tracker = ByteTrackWrapper(class_name_map=detector.class_name_map)

    with session_factory() as session:
        counter = _load_rules(session, source_id)

    stream_key = frames_stream(source_id)
    last_id = "0-0"
    while not stop_event.is_set():
        response = redis_client.xread({stream_key: last_id}, block=5000, count=5)
        if not response:
            continue
        _, messages = response[0]
        for msg_id, fields in messages:
            last_id = msg_id.decode() if isinstance(msg_id, bytes) else msg_id
            try:
                encoded = _decode(fields)
                frame = decode_frame(encoded)
                detections = detector.detect(frame.image)
                tracks = tracker.update(detections, frame.image)
                events = counter.update(frame.source_id, tracks)
                for event in events:
                    payload = event.to_dict()
                    redis_client.xadd(EVENTS_STREAM, {"payload": json.dumps(payload)})
                    redis_client.publish(LIVE_CHANNEL, json.dumps(payload))
                now = time.time()
                if now - last_heartbeat > 5:
                    with session_factory() as session:
                        job = session.query(Job).filter(Job.id == job_id).one_or_none()
                        if job:
                            job.last_seen_at = datetime.utcnow()
                            session.commit()
                    last_heartbeat = now
            except Exception as exc:
                logger.exception("Inference error: %s", exc)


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
                    logger.info("Started inference job %s", job_id)

                if action == "stop" and job_id in active:
                    active[job_id].set()
                    threads[job_id].join(timeout=5)
                    del active[job_id]
                    del threads[job_id]
                    job.status = "stopped"
                    session.commit()
                    logger.info("Stopped inference job %s", job_id)

        time.sleep(0.1)


if __name__ == "__main__":
    main()
