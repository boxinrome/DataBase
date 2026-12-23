-- Баланс загрузки и фактическое покрытие.
SELECT * FROM import_stats;

SELECT min(observed_at) AS from_utc, max(observed_at) AS to_utc,
       count(temperature_c) AS temperatures, count(dew_point_c) AS dew_points,
       count(sea_level_pressure_hpa) AS pressures, count(wind_speed_ms) AS wind_speeds
FROM observations;

