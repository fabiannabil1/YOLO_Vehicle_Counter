from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class StreamProbe:
    width: int
    height: int
    fps: Optional[float]


class FFmpegError(RuntimeError):
    pass


def probe_stream(uri: str, timeout_s: int = 5) -> StreamProbe:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate",
        "-of",
        "json",
        uri,
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=True,
        )
    except Exception as exc:
        raise FFmpegError(f"ffprobe failed for {uri}: {exc}") from exc

    payload = json.loads(result.stdout)
    streams = payload.get("streams", [])
    if not streams:
        raise FFmpegError(f"ffprobe did not return stream info for {uri}")

    stream = streams[0]
    width = int(stream.get("width", 0))
    height = int(stream.get("height", 0))
    fps = None
    rate = stream.get("r_frame_rate")
    if rate and isinstance(rate, str) and "/" in rate:
        num, den = rate.split("/", 1)
        try:
            fps = float(num) / float(den)
        except ZeroDivisionError:
            fps = None
    if width <= 0 or height <= 0:
        raise FFmpegError(f"Invalid dimensions from ffprobe: {width}x{height}")

    return StreamProbe(width=width, height=height, fps=fps)


def build_ffmpeg_cmd(
    uri: str,
    width: int,
    height: int,
    fps: Optional[float],
    rtsp_transport: str,
    timeout_s: int,
    extra_args: list[str],
) -> list[str]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
    ]
    if uri.startswith("rtsp"):
        cmd += ["-rtsp_transport", rtsp_transport]
    cmd += ["-stimeout", str(int(timeout_s * 1_000_000))]
    cmd += ["-i", uri]
    if fps:
        cmd += ["-r", str(fps)]
    cmd += ["-vf", f"scale={width}:{height}"]
    cmd += extra_args
    cmd += [
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "pipe:1",
    ]
    return cmd
