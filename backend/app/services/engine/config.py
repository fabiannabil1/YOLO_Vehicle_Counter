from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from pydantic import BaseModel, Field

from app.services.ingestion.config import SourceConfig
from app.services.inference.detector import YoloV8Detector
from app.services.counting.counter import LineRule, RoiRule


class ModelConfig(BaseModel):
    model_path: str
    device: str = "auto"
    conf: float = 0.25
    iou: float = 0.5
    class_filter: List[str] = Field(default_factory=YoloV8Detector.coco_vehicle_person_classes)


class TrackerConfig(BaseModel):
    track_thresh: float = 0.25
    match_thresh: float = 0.8
    track_buffer: int = 30
    frame_rate: int = 30


class LineRuleConfig(BaseModel):
    rule_id: str
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    classes: Optional[List[str]] = None

    def to_rule(self) -> LineRule:
        return LineRule(
            rule_id=self.rule_id,
            p1=self.p1,
            p2=self.p2,
            classes=set(self.classes) if self.classes else None,
        )


class RoiRuleConfig(BaseModel):
    rule_id: str
    polygon: List[Tuple[float, float]]
    classes: Optional[List[str]] = None

    def to_rule(self) -> RoiRule:
        return RoiRule(
            rule_id=self.rule_id,
            polygon=self.polygon,
            classes=set(self.classes) if self.classes else None,
        )


class CountingConfig(BaseModel):
    line_rules: List[LineRuleConfig] = Field(default_factory=list)
    roi_rules: List[RoiRuleConfig] = Field(default_factory=list)

    def to_line_rules(self) -> List[LineRule]:
        return [rule.to_rule() for rule in self.line_rules]

    def to_roi_rules(self) -> List[RoiRule]:
        return [rule.to_rule() for rule in self.roi_rules]


class PipelineConfig(BaseModel):
    source: SourceConfig
    model: ModelConfig
    tracker: TrackerConfig = Field(default_factory=TrackerConfig)
    counting: CountingConfig = Field(default_factory=CountingConfig)
