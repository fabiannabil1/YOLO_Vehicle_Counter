from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone

from redis import Redis
from sqlalchemy.dialects.postgresql import insert

from app.core.config import get_settings
from app.infrastructure.db.models import Count, Event
from app.infrastructure.db.sync_database import get_session_factory
from app.infrastructure.redis.queues import EVENTS_STREAM

logger = logging.getLogger(__name__)


def _bucket_minute(ts: float) -> datetime:
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.replace(second=0, microsecond=0)


def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    redis_client = Redis.from_url(settings.redis_url)
    session_factory = get_session_factory()

    last_id = "0-0"
    while True:
        response = redis_client.xread({EVENTS_STREAM: last_id}, block=5000, count=50)
        if not response:
            continue
        _, messages = response[0]
        for msg_id, fields in messages:
            last_id = msg_id.decode() if isinstance(msg_id, bytes) else msg_id
            payload_raw = fields.get(b"payload") or fields.get("payload")
            if not payload_raw:
                continue
            payload = json.loads(payload_raw.decode() if isinstance(payload_raw, bytes) else payload_raw)
            ts = float(payload["ts"])
            bucket_ts = _bucket_minute(ts)

            with session_factory() as session:
                event = Event(
                    id=payload["event_id"],
                    ts=datetime.fromtimestamp(ts, tz=timezone.utc),
                    source_id=payload["source_id"],
                    track_id=int(payload["track_id"]),
                    class_name=payload["class_name"],
                    event_type=payload["event_type"],
                    rule_id=payload["rule_id"],
                    direction=payload.get("direction"),
                    bbox=payload["bbox"],
                    extra=payload.get("extra", {}),
                )
                session.merge(event)

                stmt = insert(Count).values(
                    bucket_ts=bucket_ts,
                    source_id=payload["source_id"],
                    class_name=payload["class_name"],
                    event_type=payload["event_type"],
                    direction=payload.get("direction"),
                    count=1,
                )
                stmt = stmt.on_conflict_do_update(
                    index_elements=[
                        Count.bucket_ts,
                        Count.source_id,
                        Count.class_name,
                        Count.event_type,
                        Count.direction,
                    ],
                    set_={"count": Count.count + 1},
                )
                session.execute(stmt)
                session.commit()

        time.sleep(0.1)


if __name__ == "__main__":
    main()
