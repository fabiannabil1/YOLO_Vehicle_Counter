from __future__ import annotations

import json
from typing import Any, Dict, Iterable, Optional

import redis.asyncio as redis


EVENTS_STREAM = "cv:events"
JOBS_STREAM = "cv:jobs"
LIVE_CHANNEL = "cv:live"
FRAMES_STREAM_PREFIX = "cv:frames:"


async def publish_job_command(client: redis.Redis, job_id: str, action: str) -> str:
    return await client.xadd(JOBS_STREAM, {"job_id": job_id, "action": action})


async def publish_event(client: redis.Redis, payload: Dict[str, Any]) -> str:
    return await client.xadd(EVENTS_STREAM, {"payload": json.dumps(payload)})


async def publish_live(client: redis.Redis, payload: Dict[str, Any]) -> int:
    return await client.publish(LIVE_CHANNEL, json.dumps(payload))


async def read_job_commands(
    client: redis.Redis,
    last_id: str = "0-0",
    block_ms: int = 5000,
) -> Optional[tuple[str, list[dict[str, str]]]]:
    streams = await client.xread({JOBS_STREAM: last_id}, block=block_ms, count=10)
    if not streams:
        return None
    stream, messages = streams[0]
    return stream.decode() if isinstance(stream, bytes) else stream, [
        {k.decode(): v.decode() for k, v in fields.items()} for _id, fields in messages
    ]


async def read_events(
    client: redis.Redis,
    last_id: str = "0-0",
    block_ms: int = 5000,
) -> Optional[list[tuple[str, dict[str, str]]]]:
    streams = await client.xread({EVENTS_STREAM: last_id}, block=block_ms, count=100)
    if not streams:
        return None
    _, messages = streams[0]
    result = []
    for msg_id, fields in messages:
        decoded = {k.decode(): v.decode() for k, v in fields.items()}
        result.append((msg_id.decode(), decoded))
    return result


def frames_stream(source_id: str) -> str:
    return f"{FRAMES_STREAM_PREFIX}{source_id}"


async def push_frame(
    client: redis.Redis,
    source_id: str,
    payload: dict[str, str | bytes],
) -> str:
    return await client.xadd(frames_stream(source_id), payload, maxlen=1000, approximate=True)


async def read_frames(
    client: redis.Redis,
    source_id: str,
    last_id: str = "0-0",
    block_ms: int = 5000,
    count: int = 1,
):
    streams = await client.xread({frames_stream(source_id): last_id}, block=block_ms, count=count)
    if not streams:
        return None
    _, messages = streams[0]
    result = []
    for msg_id, fields in messages:
        decoded: dict[str, str | bytes] = {}
        for k, v in fields.items():
            key = k.decode() if isinstance(k, bytes) else k
            decoded[key] = v
        result.append((msg_id.decode(), decoded))
    return result
