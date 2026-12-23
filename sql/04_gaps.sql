-- Промежутки более 6 часов между отчётами с пригодной температурой.
WITH timeline AS (
    SELECT station_id, observed_at,
           lag(observed_at) OVER (PARTITION BY station_id ORDER BY observed_at) AS prev_at
    FROM observations
    WHERE temperature_c IS NOT NULL
)
SELECT s.station_id, s.station_name, t.prev_at AS gap_start_utc,
       t.observed_at AS gap_end_utc,
       round(date_diff('second', t.prev_at, t.observed_at) / 3600.0, 2) AS gap_hours
FROM timeline AS t
JOIN stations AS s USING (station_id)
WHERE t.observed_at - t.prev_at > INTERVAL '6 hours'
ORDER BY gap_hours DESC, s.station_id, gap_start_utc
LIMIT 20;

