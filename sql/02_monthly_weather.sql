-- Сначала усредняем внутри часа. Иначе часы с частыми отчётами имеют больший вес.
WITH hourly AS (
    SELECT station_id, date_trunc('hour', observed_at) AS hour_utc,
           avg(temperature_c) AS temperature_c,
           avg(sea_level_pressure_hpa) AS pressure_hpa,
           avg(wind_speed_ms) AS wind_speed_ms
    FROM observations
    GROUP BY station_id, hour_utc
)
SELECT s.station_id, s.station_name, date_trunc('month', h.hour_utc)::DATE AS month_utc,
       count(h.temperature_c) AS temperature_hours,
       round(avg(h.temperature_c), 2) AS mean_temperature_c,
       round(avg(h.pressure_hpa), 2) AS mean_pressure_hpa,
       round(avg(h.wind_speed_ms), 2) AS mean_wind_ms
FROM hourly AS h
JOIN stations AS s USING (station_id)
GROUP BY s.station_id, s.station_name, month_utc
ORDER BY s.station_name, month_utc;

