from __future__ import annotations

from types import SimpleNamespace
from typing import List

import numpy as np

from app.domain.models.cv import BBox, Detection, Track


class ByteTrackWrapper:
    def __init__(
        self,
        track_thresh: float = 0.25,
        match_thresh: float = 0.8,
        track_buffer: int = 30,
        frame_rate: int = 30,
        class_name_map: dict[int, str] | None = None,
    ) -> None:
        from ultralytics.trackers.byte_tracker import BYTETracker

        args = SimpleNamespace(
            track_thresh=track_thresh,
            match_thresh=match_thresh,
            track_buffer=track_buffer,
            frame_rate=frame_rate,
            mot20=False,
        )
        self.tracker = BYTETracker(args)
        self.class_name_map = class_name_map or {}

    def update(self, detections: List[Detection], frame: np.ndarray) -> List[Track]:
        if not detections:
            online_targets = self.tracker.update(
                np.empty((0, 6), dtype=np.float32),
                frame.shape[:2],
                frame.shape[:2],
            )
        else:
            dets = np.array(
                [
                    [
                        det.bbox.x1,
                        det.bbox.y1,
                        det.bbox.x2,
                        det.bbox.y2,
                        det.score,
                        det.class_id,
                    ]
                    for det in detections
                ],
                dtype=np.float32,
            )
            online_targets = self.tracker.update(dets, frame.shape[:2], frame.shape[:2])

        tracks: List[Track] = []
        for target in online_targets:
            tlbr = target.tlbr
            x1, y1, x2, y2 = [float(v) for v in tlbr]
            tracks.append(
                Track(
                    track_id=int(target.track_id),
                    bbox=BBox(x1=x1, y1=y1, x2=x2, y2=y2),
                    score=float(target.score),
                    class_id=int(getattr(target, "cls", -1)),
                    class_name=self.class_name_map.get(
                        int(getattr(target, "cls", -1)), "unknown"
                    ),
                    age=int(target.age),
                    hits=int(target.hits),
                    last_seen=float(getattr(target, "last_seen", 0.0)),
                )
            )
        return tracks
