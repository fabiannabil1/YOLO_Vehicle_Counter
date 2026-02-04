# YOLO Vehicle Counter Backend

This repository contains the backend services for a production-ready vehicle and people counting platform.

## Services
- API (FastAPI) for source/rule/job management and stats queries.
- WebSocket gateway for live events.
- Ingestion worker to pull frames (FFmpeg / webcam) and push to Redis.
- Inference worker (YOLOv8 + ByteTrack) to detect/track/count and emit events.
- Aggregator worker to write events and time-series counts into TimescaleDB.

## Quick start (local)
1. Create and load environment variables from `backend/deployments/env/.env.example`.
2. Start services:

```bash
cd backend/deployments
Docker compose up --build
```

3. Create schema:

```bash
psql "$DATABASE_URL" -f ../app/infrastructure/db/schema.sql
```

## Seed demo data
PowerShell (Windows):

```powershell
cd backend
./scripts/seed_demo.ps1 -SourceUri "rtsp://user:pass@ip/stream"
```

Optional reset rules each run:

```powershell
./scripts/seed_demo.ps1 -SourceUri "rtsp://user:pass@ip/stream" -ResetRules
```

Stop existing jobs before starting new:

```powershell
./scripts/seed_demo.ps1 -SourceUri "rtsp://user:pass@ip/stream" -StopExistingJobs
```

After seeding, the job starts automatically and live events are available via WebSocket.

## Web UI
Open `http://localhost:8000/ui` after the stack is running.

## Key paths
- API: `backend/app/main.py`
- WebSocket: `backend/app/ws_main.py`
- Workers: `backend/app/workers/ingestion_worker.py`, `backend/app/workers/inference_worker.py`, `backend/app/workers/aggregator_worker.py`
- DB schema: `backend/app/infrastructure/db/schema.sql`
- Example analytics: `backend/app/infrastructure/db/examples.sql`
