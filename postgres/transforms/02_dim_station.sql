-- PostgreSQL variant of sql/transforms/02_dim_station.sql.
-- Gold dimension: measuring stations.
-- The network is the operating Land network (16 Laender networks plus
-- the UBA's own network), so network_name doubles as the Land column
-- for the Power BI dashboard. station_key is the API station id
-- (natural key used as the dimension key, documented in PLAN.md).
--
-- Dialect changes vs DuckDB:
-- * read_parquet('{BRONZE_STATIONS}') becomes the bronze.stations
--   staging table (see 00_schema.sql).
-- * DuckDB TRY_CAST does not exist in PostgreSQL. The longitude,
--   latitude and date columns arrive as text; they are cast through
--   NULLIF so empty strings become NULL instead of erroring, and the
--   values are numeric/date strings in the source data. If a future
--   load ever carries a non-numeric coordinate, that row fails loudly
--   at load time instead of silently becoming NULL; that is the
--   documented trade-off in postgres/README.md.

DROP TABLE IF EXISTS gold.dim_station;
CREATE TABLE gold.dim_station AS
SELECT
    CAST(station_id AS INTEGER)                AS station_key,
    station_code,
    station_name,
    station_city,
    network_code,
    network_name                               AS land,
    station_type_name                          AS station_type,
    station_setting_short_name                 AS station_setting,
    CAST(NULLIF(station_longitude, '') AS DOUBLE PRECISION) AS longitude,
    CAST(NULLIF(station_latitude, '') AS DOUBLE PRECISION)  AS latitude,
    station_zip_code                           AS zip_code,
    CAST(NULLIF(station_active_from, '') AS DATE) AS active_from,
    CAST(NULLIF(station_active_to, '') AS DATE)   AS active_to,
    (station_active_to IS NULL OR station_active_to = '') AS is_active
FROM bronze.stations;
