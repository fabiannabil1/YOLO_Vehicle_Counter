from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.infrastructure.redis.client import get_redis
from app.infrastructure.redis.queues import LIVE_CHANNEL


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    yield


app = FastAPI(title="YOLO Vehicle Counter WS", lifespan=lifespan)


@app.websocket("/ws/live")
async def ws_live(ws: WebSocket) -> None:
    await ws.accept()
    client = get_redis()
    pubsub = client.pubsub()
    await pubsub.subscribe(LIVE_CHANNEL)
    try:
        async for message in pubsub.listen():
            if message.get("type") == "message":
                data = message.get("data")
                if isinstance(data, bytes):
                    await ws.send_text(data.decode())
                else:
                    await ws.send_text(str(data))
    finally:
        await pubsub.unsubscribe(LIVE_CHANNEL)
        await pubsub.close()
