from __future__ import annotations

from typing import Iterable, List, Optional, Sequence

import numpy as np
import torch
from ultralytics import YOLO

from app.domain.models.cv import BBox, Detection


class YoloV8Detector:
    def __init__(
        self,
        model_path: str,
        device: str = "auto",
        conf: float = 0.25,
        iou: float = 0.5,
        class_filter: Optional[Sequence[str]] = None,
    ) -> None:
        self.conf = conf
        self.iou = iou
        if device == "auto":
            self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        self.model = YOLO(model_path)
        self.model.to(self.device)
        if isinstance(self.model.names, dict):
            self.class_name_map = self.model.names
        else:
            self.class_name_map = {i: name for i, name in enumerate(self.model.names)}
        self.class_filter = set(class_filter or [])

    def detect(self, frame: np.ndarray) -> List[Detection]:
        results = self.model.predict(
            source=frame,
            conf=self.conf,
            iou=self.iou,
            device=self.device,
            verbose=False,
        )
        if not results:
            return []
        result = results[0]
        names = result.names
        detections: List[Detection] = []
        boxes = result.boxes
        if boxes is None:
            return detections
        for xyxy, score, cls_id in zip(boxes.xyxy, boxes.conf, boxes.cls):
            class_id = int(cls_id)
            class_name = names.get(class_id, str(class_id))
            if self.class_filter and class_name not in self.class_filter:
                continue
            x1, y1, x2, y2 = [float(v) for v in xyxy.tolist()]
            detections.append(
                Detection(
                    bbox=BBox(x1=x1, y1=y1, x2=x2, y2=y2),
                    score=float(score),
                    class_id=class_id,
                    class_name=class_name,
                )
            )
        return detections

    @staticmethod
    def coco_vehicle_person_classes() -> List[str]:
        return ["car", "bus", "truck", "motorcycle", "person"]
