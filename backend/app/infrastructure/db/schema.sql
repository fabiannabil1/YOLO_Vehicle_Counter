-- Schema setup for metadata + TimescaleDB metrics
CREATE TABLE IF NOT EXISTS sources (
  id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  type VARCHAR(32) NOT NULL,
  uri TEXT NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  width INT,
  height INT,
  input_fps FLOAT,
  target_fps FLOAT,
  frame_skip INT NOT NULL DEFAULT 0,
  config JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS rules (
  id VARCHAR(64) PRIMARY KEY,
  source_id VARCHAR(64) NOT NULL,
  rule_type VARCHAR(32) NOT NULL,
  config JSONB NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS jobs (
  id VARCHAR(64) PRIMARY KEY,
  source_id VARCHAR(64) NOT NULL,
  status VARCHAR(32) NOT NULL,
  last_seen_at TIMESTAMP,
  error TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS events (
  ts TIMESTAMPTZ NOT NULL,
  id TEXT NOT NULL,
  source_id TEXT NOT NULL,
  track_id INT NOT NULL,
  class_name TEXT NOT NULL,
  event_type TEXT NOT NULL,
  rule_id TEXT NOT NULL,
  direction TEXT,
  bbox JSONB NOT NULL,
  extra JSONB NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY (ts, id)
);

CREATE TABLE IF NOT EXISTS counts (
  bucket_ts TIMESTAMPTZ NOT NULL,
  source_id TEXT NOT NULL,
  class_name TEXT NOT NULL,
  event_type TEXT NOT NULL,
  direction TEXT,
  count INT NOT NULL DEFAULT 0,
  PRIMARY KEY (bucket_ts, source_id, class_name, event_type, direction)
);

-- Timescale hypertables (requires extension)
CREATE EXTENSION IF NOT EXISTS timescaledb;
SELECT create_hypertable('events', 'ts', if_not_exists => TRUE);
SELECT create_hypertable('counts', 'bucket_ts', if_not_exists => TRUE);
