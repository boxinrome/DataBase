-- Доля часов 2023 года с хотя бы одним пригодным замером температуры.
WITH coverage AS (
    SELECT station_id,
           count(DISTINCT date_trunc('hour', observed_at)) AS hours_with_temperature
    FROM observations
    WHERE observed_at >= TIMESTAMP '2023-01-01'
      AND observed_at < TIMESTAMP '2024-01-01'
      AND temperature_c IS NOT NULL
    GROUP BY station_id
)
SELECT s.station_id, s.station_name,
       coalesce(c.hours_with_temperature, 0) AS hours_with_temperature,
       round(100.0 * coalesce(c.hours_with_temperature, 0)
             / date_diff('hour', DATE '2023-01-01', DATE '2024-01-01'), 2)
           AS coverage_pct
FROM stations AS s
LEFT JOIN coverage AS c USING (station_id)
ORDER BY coverage_pct, s.station_id;

