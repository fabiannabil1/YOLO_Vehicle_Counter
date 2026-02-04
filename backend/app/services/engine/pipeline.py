from __future__ import annotations

import json
import logging
from typing import Iterable, Optional, Protocol

from app.domain.models.cv import Event
from app.services.counting.counter import CountingEngine
from app.services.engine.config import PipelineConfig
from app.services.ingestion.source import create_source
from app.services.inference.detector import YoloV8Detector
from app.services.tracking.byte_tracker import ByteTrackWrapper


logger = logging.getLogger(__name__)


class EventSink(Protocol):
    def emit(self, event: Event) -> None:
        ...


class StdoutEventSink:
    def emit(self, event: Event) -> None:
        print(json.dumps(event.to_dict(), ensure_ascii=False))


def run_pipeline(
    config: PipelineConfig,
    sink: Optional[EventSink] = None,
    max_frames: Optional[int] = None,
) -> None:
    sink = sink or StdoutEventSink()
    source = create_source(config.source)
    detector = YoloV8Detector(
        model_path=config.model.model_path,
        device=config.model.device,
        conf=config.model.conf,
        iou=config.model.iou,
        class_filter=config.model.class_filter,
    )
    tracker = ByteTrackWrapper(
        track_thresh=config.tracker.track_thresh,
        match_thresh=config.tracker.match_thresh,
        track_buffer=config.tracker.track_buffer,
        frame_rate=config.tracker.frame_rate,
        class_name_map=detector.class_name_map,
    )
    counter = CountingEngine(
        line_rules=config.counting.to_line_rules(),
        roi_rules=config.counting.to_roi_rules(),
    )

    processed = 0
    for frame in source.frames():
        try:
            detections = detector.detect(frame.image)
            tracks = tracker.update(detections, frame.image)
            events = counter.update(frame.source_id, tracks)
            for event in events:
                sink.emit(event)
        except Exception as exc:
            logger.exception("Pipeline error on frame %s: %s", frame.frame_id, exc)
        processed += 1
        if max_frames and processed >= max_frames:
            break
