from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from typing import Generator, Optional

import numpy as np

from app.domain.models.cv import Frame
from app.services.ingestion.config import SourceConfig, SourceType
from app.services.ingestion.ffmpeg import FFmpegError, build_ffmpeg_cmd, probe_stream


@dataclass
class SourceState:
    frame_id: int = 0
    last_emit_ts: float = 0.0


class FrameSource:
    def __init__(self, config: SourceConfig):
        self.config = config
        self.state = SourceState()

    def frames(self) -> Generator[Frame, None, None]:
        raise NotImplementedError

    def _should_emit(self, ts: float) -> bool:
        if not self.config.target_fps:
            return True
        min_interval = 1.0 / self.config.target_fps
        return (ts - self.state.last_emit_ts) >= min_interval

    def _mark_emit(self, ts: float) -> None:
        self.state.last_emit_ts = ts


class FFmpegFrameSource(FrameSource):
    def __init__(self, config: SourceConfig):
        super().__init__(config)
        self._width = config.width
        self._height = config.height
        self._fps = config.input_fps

    def _resolve_stream(self) -> None:
        if self._width and self._height:
            return
        probe = probe_stream(self.config.uri, timeout_s=self.config.ffmpeg.timeout_s)
        self._width = probe.width
        self._height = probe.height
        if not self._fps:
            self._fps = probe.fps

    def _open_process(self):
        self._resolve_stream()
        if not self._width or not self._height:
            raise FFmpegError("Unable to resolve stream dimensions")
        cmd = build_ffmpeg_cmd(
            self.config.uri,
            self._width,
            self._height,
            self._fps,
            self.config.ffmpeg.rtsp_transport,
            self.config.ffmpeg.timeout_s,
            self.config.ffmpeg.extra_args,
        )
        return cmd

    def frames(self) -> Generator[Frame, None, None]:
        retry = 0
        delay = self.config.reconnect.base_delay_s
        while True:
            try:
                cmd = self._open_process()
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                frame_size = int(self._width * self._height * 3)
                while True:
                    if process.stdout is None:
                        raise FFmpegError("ffmpeg stdout not available")
                    raw = process.stdout.read(frame_size)
                    if len(raw) != frame_size:
                        raise FFmpegError("Incomplete frame read")
                    if self.config.frame_skip and (self.state.frame_id % (self.config.frame_skip + 1) != 0):
                        self.state.frame_id += 1
                        continue
                    ts = time.time()
                    if not self._should_emit(ts):
                        self.state.frame_id += 1
                        continue
                    frame = np.frombuffer(raw, dtype=np.uint8).reshape(
                        (self._height, self._width, 3)
                    )
                    self._mark_emit(ts)
                    self.state.frame_id += 1
                    yield Frame(
                        image=frame,
                        ts=ts,
                        frame_id=self.state.frame_id,
                        source_id=self.config.source_id,
                    )
            except Exception:
                if "process" in locals():
                    process.kill()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
                if not self.config.reconnect.enabled:
                    break
                retry += 1
                if self.config.reconnect.max_retries and retry > self.config.reconnect.max_retries:
                    break
                time.sleep(min(delay, self.config.reconnect.max_delay_s))
                delay = min(delay * 2.0, self.config.reconnect.max_delay_s)


class OpenCVFrameSource(FrameSource):
    def frames(self) -> Generator[Frame, None, None]:
        import cv2

        uri = int(self.config.uri) if self.config.uri.isdigit() else self.config.uri
        cap = cv2.VideoCapture(uri)
        if not cap.isOpened():
            raise RuntimeError(f"Unable to open webcam source {self.config.uri}")

        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if self.config.frame_skip and (self.state.frame_id % (self.config.frame_skip + 1) != 0):
                    self.state.frame_id += 1
                    continue
                ts = time.time()
                if not self._should_emit(ts):
                    self.state.frame_id += 1
                    continue
                self._mark_emit(ts)
                self.state.frame_id += 1
                yield Frame(
                    image=frame,
                    ts=ts,
                    frame_id=self.state.frame_id,
                    source_id=self.config.source_id,
                )
        finally:
            cap.release()


def create_source(config: SourceConfig) -> FrameSource:
    if config.type in (SourceType.RTSP, SourceType.HLS, SourceType.FILE):
        return FFmpegFrameSource(config)
    if config.type == SourceType.WEBCAM:
        return OpenCVFrameSource(config)
    raise ValueError(f"Unsupported source type: {config.type}")
