-- Gold dimension: measuring stations.
-- The network is the operating Land network (16 Laender networks plus the
-- UBA's own network), so network_name doubles as the Land column for the
-- Power BI dashboard. station_key is the API station id in Stage 1
-- (natural key used as the dimension key, documented in PLAN.md).
CREATE OR REPLACE TABLE gold.dim_station AS
SELECT
    CAST(station_id AS INTEGER)            AS station_key,
    station_code,
    station_name,
    station_city,
    network_code,
    network_name                           AS land,
    station_type_name                      AS station_type,
    station_setting_short_name             AS station_setting,
    TRY_CAST(station_longitude AS DOUBLE)  AS longitude,
    TRY_CAST(station_latitude AS DOUBLE)   AS latitude,
    station_zip_code                       AS zip_code,
    TRY_CAST(station_active_from AS DATE)  AS active_from,
    TRY_CAST(NULLIF(station_active_to, '') AS DATE) AS active_to,
    (station_active_to IS NULL OR station_active_to = '') AS is_active
FROM read_parquet('{BRONZE_STATIONS}');
