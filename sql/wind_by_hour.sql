-- Средняя скорость ветра по часам суток на станции Ян-Майен
WITH hourly AS (
    SELECT date_trunc('hour', observed_at) AS hour_utc, avg(wind_speed_ms) AS speed
    FROM observations
    WHERE station_id = '01001099999' AND wind_speed_ms IS NOT NULL
    GROUP BY hour_utc
)
SELECT hour(hour_utc) AS "Час UTC", round(avg(speed), 2) AS "Ветер, м/с"
FROM hourly
GROUP BY 1
ORDER BY 1;
