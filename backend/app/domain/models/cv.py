from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple
import time
import uuid


@dataclass(frozen=True)
class BBox:
    x1: float
    y1: float
    x2: float
    y2: float

    def as_xyxy(self) -> Tuple[float, float, float, float]:
        return (self.x1, self.y1, self.x2, self.y2)

    def center(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)


@dataclass(frozen=True)
class Frame:
    image: "Any"
    ts: float
    frame_id: int
    source_id: str


@dataclass(frozen=True)
class Detection:
    bbox: BBox
    score: float
    class_id: int
    class_name: str


@dataclass(frozen=True)
class Track:
    track_id: int
    bbox: BBox
    score: float
    class_id: int
    class_name: str
    age: int
    hits: int
    last_seen: float


@dataclass(frozen=True)
class Event:
    event_id: str
    ts: float
    source_id: str
    track_id: int
    class_name: str
    event_type: str
    rule_id: str
    direction: Optional[str]
    bbox: BBox
    extra: Dict[str, Any]

    @staticmethod
    def new(
        source_id: str,
        track_id: int,
        class_name: str,
        event_type: str,
        rule_id: str,
        bbox: BBox,
        direction: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> "Event":
        return Event(
            event_id=uuid.uuid4().hex,
            ts=time.time(),
            source_id=source_id,
            track_id=track_id,
            class_name=class_name,
            event_type=event_type,
            rule_id=rule_id,
            direction=direction,
            bbox=bbox,
            extra=extra or {},
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "ts": self.ts,
            "source_id": self.source_id,
            "track_id": self.track_id,
            "class_name": self.class_name,
            "event_type": self.event_type,
            "rule_id": self.rule_id,
            "direction": self.direction,
            "bbox": [self.bbox.x1, self.bbox.y1, self.bbox.x2, self.bbox.y2],
            "extra": self.extra,
        }
