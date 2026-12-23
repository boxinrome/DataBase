-- Самый жаркий и самый холодный зарегистрированный замер каждой станции.
WITH ranked AS (
    SELECT station_id, observed_at, temperature_c,
           row_number() OVER (
               PARTITION BY station_id ORDER BY temperature_c DESC, observed_at
           ) AS hot_rank,
           row_number() OVER (
               PARTITION BY station_id ORDER BY temperature_c, observed_at
           ) AS cold_rank
    FROM observations
    WHERE temperature_c IS NOT NULL
)
SELECT s.station_id, s.station_name,
       max(r.temperature_c) FILTER (WHERE hot_rank = 1) AS max_c,
       max(r.observed_at) FILTER (WHERE hot_rank = 1) AS max_at_utc,
       min(r.temperature_c) FILTER (WHERE cold_rank = 1) AS min_c,
       min(r.observed_at) FILTER (WHERE cold_rank = 1) AS min_at_utc
FROM ranked AS r
JOIN stations AS s USING (station_id)
WHERE hot_rank = 1 OR cold_rank = 1
GROUP BY s.station_id, s.station_name
ORDER BY max_c DESC, s.station_id;

