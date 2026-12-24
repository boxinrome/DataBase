-- В архиве ISD выбранные величины хранятся в десятых долях единиц измерения.
-- Учитываем коды качества, прошедшие проверку, в том числе коды из источника данных.
CREATE TEMP MACRO measurement(value_text, flag, missing) AS (
    CASE WHEN flag IN ('0', '1', '4', '5', '9')
         THEN NULLIF(try_cast(value_text AS INTEGER), missing) / 10.0 END
);

CREATE TEMP TABLE parsed AS
SELECT
    station AS station_id,
    try_cast(date AS TIMESTAMP) AS observed_at,
    "name" AS station_name,
    try_cast(latitude AS DOUBLE) AS latitude,
    try_cast(longitude AS DOUBLE) AS longitude,
    NULLIF(try_cast(elevation AS DOUBLE), 9999) AS elevation_m,
    report_type,
    "source" AS report_source,
    measurement(split_part(tmp, ',', 1), split_part(tmp, ',', 2), 9999)
        AS temperature_c,
    measurement(split_part(dew, ',', 1), split_part(dew, ',', 2), 9999)
        AS dew_point_c,
    measurement(split_part(slp, ',', 1), split_part(slp, ',', 2), 99999)
        AS sea_level_pressure_hpa,
    measurement(split_part(wnd, ',', 4), split_part(wnd, ',', 5), 9999)
        AS wind_speed_ms
FROM raw
WHERE regexp_full_match(station, '[A-Z0-9]{11}')
  AND try_cast(date AS TIMESTAMP) IS NOT NULL;

INSERT INTO stations
SELECT station_id, station_name, latitude, longitude, elevation_m
FROM parsed
QUALIFY row_number() OVER (
    PARTITION BY station_id
    ORDER BY observed_at DESC, station_name, latitude, longitude, elevation_m
) = 1;

-- Для каждого момента времени сохраняем один отчёт целиком. Выбираем отчёт с наибольшим числом пригодных значений.
INSERT INTO observations
SELECT station_id, observed_at, report_type,
       temperature_c, dew_point_c, sea_level_pressure_hpa, wind_speed_ms
FROM parsed
QUALIFY row_number() OVER (
    PARTITION BY station_id, observed_at
    ORDER BY ((temperature_c IS NOT NULL)::INT + (dew_point_c IS NOT NULL)::INT + (sea_level_pressure_hpa IS NOT NULL)::INT + (wind_speed_ms IS NOT NULL)::INT) DESC,
             report_type, report_source, temperature_c, dew_point_c,
             sea_level_pressure_hpa, wind_speed_ms
) = 1
ORDER BY observed_at, station_id;

INSERT INTO import_stats
SELECT raw_count, raw_count - parsed_count, parsed_count - observations_count,
       observations_count, (SELECT count(*) FROM stations)
FROM (SELECT count(*) AS raw_count FROM raw),
     (SELECT count(*) AS parsed_count FROM parsed),
     (SELECT count(*) AS observations_count FROM observations);

