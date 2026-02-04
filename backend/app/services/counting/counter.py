from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from app.domain.models.cv import Event, Track
from app.services.counting.geometry import crossing_direction, line_side, point_in_polygon


@dataclass
class LineRule:
    rule_id: str
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    classes: Optional[Set[str]] = None


@dataclass
class RoiRule:
    rule_id: str
    polygon: List[Tuple[float, float]]
    classes: Optional[Set[str]] = None


@dataclass
class TrackState:
    last_center: Tuple[float, float] | None = None
    line_sides: Dict[str, float] = field(default_factory=dict)
    rois_inside: Set[str] = field(default_factory=set)


class CountingEngine:
    def __init__(
        self,
        line_rules: Iterable[LineRule] = (),
        roi_rules: Iterable[RoiRule] = (),
    ) -> None:
        self.line_rules = list(line_rules)
        self.roi_rules = list(roi_rules)
        self.track_state: Dict[int, TrackState] = {}

    def update(self, source_id: str, tracks: List[Track]) -> List[Event]:
        events: List[Event] = []
        for track in tracks:
            state = self.track_state.setdefault(track.track_id, TrackState())
            center = track.bbox.center()

            # Line crossing
            for rule in self.line_rules:
                if rule.classes and track.class_name not in rule.classes:
                    continue
                curr_side = line_side(rule.p1, rule.p2, center)
                prev_side = state.line_sides.get(rule.rule_id)
                if prev_side is not None:
                    direction = crossing_direction(prev_side, curr_side)
                    if direction:
                        events.append(
                            Event.new(
                                source_id=source_id,
                                track_id=track.track_id,
                                class_name=track.class_name,
                                event_type="line_cross",
                                rule_id=rule.rule_id,
                                direction=direction,
                                bbox=track.bbox,
                                extra={"prev_side": prev_side, "curr_side": curr_side},
                            )
                        )
                state.line_sides[rule.rule_id] = curr_side

            # ROI enter/exit
            for rule in self.roi_rules:
                if rule.classes and track.class_name not in rule.classes:
                    continue
                inside = point_in_polygon(center, rule.polygon)
                if inside and rule.rule_id not in state.rois_inside:
                    state.rois_inside.add(rule.rule_id)
                    events.append(
                        Event.new(
                            source_id=source_id,
                            track_id=track.track_id,
                            class_name=track.class_name,
                            event_type="roi_enter",
                            rule_id=rule.rule_id,
                            bbox=track.bbox,
                        )
                    )
                if not inside and rule.rule_id in state.rois_inside:
                    state.rois_inside.remove(rule.rule_id)
                    events.append(
                        Event.new(
                            source_id=source_id,
                            track_id=track.track_id,
                            class_name=track.class_name,
                            event_type="roi_exit",
                            rule_id=rule.rule_id,
                            bbox=track.bbox,
                        )
                    )

            state.last_center = center

        return events
