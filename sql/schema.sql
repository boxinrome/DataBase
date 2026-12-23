CREATE TABLE source_files (url VARCHAR PRIMARY KEY);

CREATE TABLE stations (
    station_id VARCHAR PRIMARY KEY,
    station_name VARCHAR,
    latitude DOUBLE CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE CHECK (longitude BETWEEN -180 AND 180),
    elevation_m DOUBLE
);

CREATE TABLE observations (
    station_id VARCHAR REFERENCES stations (station_id),
    observed_at TIMESTAMP NOT NULL,
    report_type VARCHAR,
    temperature_c DOUBLE,
    dew_point_c DOUBLE,
    sea_level_pressure_hpa DOUBLE,
    wind_speed_ms DOUBLE,
    PRIMARY KEY (station_id, observed_at)
);

CREATE TABLE import_stats (
    input_reports BIGINT,
    invalid_key_reports BIGINT,
    duplicate_reports BIGINT,
    loaded_observations BIGINT,
    loaded_stations BIGINT
);

