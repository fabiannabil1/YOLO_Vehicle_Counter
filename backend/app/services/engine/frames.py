from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from app.domain.models.cv import Frame


@dataclass(frozen=True)
class EncodedFrame:
    source_id: str
    frame_id: int
    ts: float
    data: bytes
    width: int
    height: int


def encode_frame(frame: Frame, jpeg_quality: int = 80) -> EncodedFrame:
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)]
    ok, buf = cv2.imencode(".jpg", frame.image, encode_params)
    if not ok:
        raise RuntimeError("Failed to encode frame")
    height, width = frame.image.shape[:2]
    return EncodedFrame(
        source_id=frame.source_id,
        frame_id=frame.frame_id,
        ts=frame.ts,
        data=buf.tobytes(),
        width=width,
        height=height,
    )


def decode_frame(encoded: EncodedFrame) -> Frame:
    arr = np.frombuffer(encoded.data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("Failed to decode frame")
    return Frame(
        image=img,
        ts=encoded.ts,
        frame_id=encoded.frame_id,
        source_id=encoded.source_id,
    )
