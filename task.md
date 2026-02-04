You are a senior software engineer and computer vision engineer.
You are building a PRODUCTION-READY vehicle & people counting web platform.

System goals:
- Count vehicles and people accurately using YOLO + object tracking
- Support multiple video sources:
  - RTSP (IP camera)
  - HLS / m3u8
  - Video files (mp4, avi, mkv)
  - USB / local camera
- Provide real-time and historical statistics
- Be scalable, observable, and maintainable
- GPU-accelerated inference (CUDA when available)

Constraints:
- Python backend
- FastAPI as API server
- YOLOv8 (Ultralytics) for detection
- ByteTrack for tracking
- FFmpeg for stream ingestion
- PostgreSQL + TimescaleDB for statistics
- Redis for queue & buffering
- Dockerized services
- Clean, modular architecture
- Production-grade error handling, logging, and configuration

Non-goals:
- No notebooks
- No single-file scripts
- No demo-only shortcuts
- No blocking calls in API layer

Deliverables:
- Folder structure
- Core services implementation
- Clear separation of concerns
- Configurable via environment variables
- Ready to deploy on a GPU server


sub task 1
Design a production-ready system architecture for this platform.

Output:
1. High-level architecture description (services & data flow)
2. Docker-based service separation
3. Folder structure for backend repository
4. Responsibilities of each module

Include:
- Stream ingestion service
- Inference worker service
- Tracking & counting logic
- Statistics aggregation
- API layer
- WebSocket layer
- Database schema overview
- Logging & monitoring strategy

Do NOT write code yet.
Focus on correctness, scalability, and maintainability.

sub task 1 output
High-level architecture (services and data flow):
- Control plane: API manages sources, rules, and jobs in PostgreSQL. It publishes commands to Redis.
- Data plane: Ingestion pulls streams with FFmpeg, normalizes frames, and pushes frames or frame indices to Redis.
- Inference workers consume from Redis, run YOLOv8 on GPU, pass detections to ByteTrack, apply counting rules, and emit events.
- Aggregator consumes events, writes raw events (optional) and aggregates to TimescaleDB.
- WebSocket service streams live counts from Redis pub/sub or a live cache table.
- Observability stack collects logs, metrics, and traces from all services.

Docker-based service separation:
- api-service: FastAPI REST + auth + config.
- ws-service: FastAPI/Starlette WebSocket gateway for live counters.
- ingestion-service: FFmpeg based stream ingestion and frame extraction.
- inference-worker: YOLOv8 + ByteTrack + counting rules, GPU enabled.
- stats-aggregator: event consumer and TimescaleDB writer.
- postgres-timescale: metadata + time-series metrics.
- redis: queues, buffering, pub/sub.
- observability: prometheus, grafana, loki or elk (optional).

Backend folder structure:
- backend/
- backend/app/
- backend/app/api/
- backend/app/api/v1/
- backend/app/api/v1/routes/
- backend/app/api/v1/schemas/
- backend/app/api/ws/
- backend/app/core/
- backend/app/domain/
- backend/app/domain/models/
- backend/app/domain/rules/
- backend/app/domain/events/
- backend/app/services/
- backend/app/services/ingestion/
- backend/app/services/inference/
- backend/app/services/tracking/
- backend/app/services/counting/
- backend/app/services/aggregation/
- backend/app/infrastructure/
- backend/app/infrastructure/db/
- backend/app/infrastructure/db/migrations/
- backend/app/infrastructure/db/repositories/
- backend/app/infrastructure/redis/
- backend/app/infrastructure/ffmpeg/
- backend/app/infrastructure/observability/
- backend/app/workers/
- backend/app/tests/
- backend/docker/
- backend/deployments/
- backend/scripts/
- backend/README.md

Responsibilities of each module:
- api: REST endpoints for sources, rules, jobs, and statistics.
- api/ws: live counters over WebSocket, read-only.
- core: configuration, logging, security, errors.
- domain: counting rules, events, and shared models.
- services/ingestion: FFmpeg process control, sampling, reconnects.
- services/inference: model loading, batching, GPU/CPU selection.
- services/tracking: ByteTrack association and track lifecycle.
- services/counting: line crossing and ROI logic, class filters.
- services/aggregation: event reduction and rollup logic.
- infrastructure/db: ORM models, migrations, repositories.
- infrastructure/redis: queues, pub/sub, buffering, backpressure.
- infrastructure/ffmpeg: command builders and health checks.
- infrastructure/observability: metrics, tracing, log setup.
- workers: inference and aggregation worker entry points.
- tests: unit, integration, and load tests.

Database schema overview:
- sources: id, name, type, uri, enabled, fps, config_json.
- rules: id, source_id, class_filter, zones_json, direction.
- jobs: id, source_id, status, last_seen_at, error.
- events (optional): id, source_id, ts, class, track_id, direction, metadata_json.
- counts (timescale): ts, source_id, class, direction, count.
- tracks (timescale): ts, source_id, active_tracks, fps_in, fps_out.

Logging and monitoring strategy:
- Structured JSON logs with correlation ids per stream and job.
- Prometheus metrics: fps, queue depth, latency, gpu util, drop rate.
- Tracing for ingestion to inference to aggregation path.
- Alerts: stream offline, inference latency spikes, queue overflow, db errors.


sub task 2
Implement the core computer vision engine.

Requirements:
- Python module
- Input sources:
  - RTSP
  - m3u8 (HLS)
  - local video file
  - webcam
- Unified ingestion interface
- Frame skipping & FPS control
- YOLOv8 detection using Ultralytics
- ByteTrack tracking
- Line-crossing & ROI-based counting
- Support multiple classes (car, bus, truck, motorcycle, person)
- Stable unique IDs per object
- Emit structured events (JSON)

Output:
- Clean Python package
- Example config
- Clear function boundaries
- No hardcoded paths
- GPU/CPU auto-detection
- Graceful stream reconnect logic

Focus on production robustness, not demo simplicity.

sub task 3
Build the backend services using FastAPI.

Requirements:
- REST API:
  - Register camera / video source
  - Start / stop processing
  - Query statistics (time range, camera, object type)
- WebSocket endpoint for real-time counters
- PostgreSQL + TimescaleDB schema
- Redis for buffering events
- Background workers for aggregation
- Async, non-blocking design
- Proper error handling
- Structured logging
- OpenAPI documentation

Include:
- SQL schema
- ORM models (SQLAlchemy)
- Example queries for analytics
- Time-series aggregation
- Docker-ready configuration

Do NOT include frontend code.

optional
Add production hardening features:
- Health checks
- Metrics (Prometheus compatible)
- Graceful shutdown
- GPU memory management
- Configuration validation
- Rate limiting
- Camera permission & access control



IMPORTANT REQUIREMENTS:

1. The system MUST support multi-class object counting:
   - Vehicles: car, motorcycle, bus, truck
   - Humans: person

2. Each camera MUST support configurable counting modes:
   - vehicle
   - people
   - mixed

3. Counting logic MUST:
   - Track objects using persistent IDs
   - Count based on line-crossing or ROI rules
   - Group statistics by object_class and direction

4. Data model MUST allow:
   - Aggregation per camera
   - Aggregation per object_class
   - Time-series analytics

5. The system MUST behave like a professional CCTV analytics platform,
   supporting both traffic analysis and people counting use cases.
