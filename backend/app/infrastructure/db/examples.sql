-- Example analytics queries
-- Counts by class for a time range
SELECT class_name, SUM(count) AS total
FROM counts
WHERE source_id = 'cam_001'
  AND bucket_ts BETWEEN NOW() - INTERVAL '1 hour' AND NOW()
GROUP BY class_name
ORDER BY total DESC;

-- Directional counts for a rule
SELECT direction, SUM(count) AS total
FROM counts
WHERE source_id = 'cam_001'
  AND event_type = 'line_cross'
  AND bucket_ts BETWEEN NOW() - INTERVAL '1 day' AND NOW()
GROUP BY direction;

-- Last known events
SELECT *
FROM events
WHERE source_id = 'cam_001'
ORDER BY ts DESC
LIMIT 100;
