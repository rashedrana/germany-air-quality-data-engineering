-- PostgreSQL variant of sql/transforms/04b_no2_daily_from_hourly.sql.
-- Silver supplement: NO2 daily means derived from the hourly scope.
-- The UBA API publishes no daily-mean scope for NO2 (verified live
-- 2026-12-05 by probing all six scopes for all six core components), so
-- the daily product is derived here from scope 2 hourly values
-- (src/ingest_no2_hourly.py). A day counts only with at least 18 hourly
-- values with a measurement (75 percent data capture, the EU reference
-- threshold for a valid daily mean). scope_id is set to 1 because the
-- result IS the daily average product; provenance is kept in
-- source_chunk and in the hours_reported column.
--
-- Dialect change vs DuckDB: read_parquet('{BRONZE_NO2_HOURLY}')
-- becomes the bronze.no2_hourly staging table (see 00_schema.sql).
-- AVG, GROUP BY and HAVING are identical.

DROP TABLE IF EXISTS silver.no2_daily_from_hourly;
CREATE TABLE silver.no2_daily_from_hourly AS
SELECT
    station_id,
    CAST(component_id AS INTEGER)   AS component_id,
    1                               AS scope_id,
    CAST(date_start_raw AS DATE)    AS measurement_date,
    AVG(CAST(value AS DOUBLE PRECISION)) AS value,
    CAST(NULL AS INTEGER)           AS quality_index,
    'no2_hourly_derived'            AS source_chunk,
    MAX(ingested_at)                AS ingested_at,
    COUNT(value)                    AS hours_reported
FROM bronze.no2_hourly
WHERE value IS NOT NULL
GROUP BY station_id, component_id, CAST(date_start_raw AS DATE)
HAVING COUNT(value) >= 18;
