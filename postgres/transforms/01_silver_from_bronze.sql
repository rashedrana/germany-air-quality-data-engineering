-- PostgreSQL variant of sql/transforms/01_silver_from_bronze.sql.
-- Silver: cleaned, typed daily measurements.
-- Rules: cast types, take the calendar date of the API timestamp as the
-- measurement date, drop rows without a value, de-duplicate on
-- (station, component, scope, date) keeping the most recently ingested
-- row. The scope is part of the key because ozone exists at both the
-- daily scope and the 8 hour maximum scope for the same calendar day.
--
-- Dialect changes vs DuckDB:
-- * read_parquet('{BRONZE_MEASURES}') becomes the bronze.measures
--   staging table (see 00_schema.sql).
-- * DuckDB QUALIFY does not exist in PostgreSQL: the ROW_NUMBER()
--   de-duplication is written as a subquery with WHERE rn = 1.
-- * CREATE OR REPLACE TABLE ... AS does not exist in PostgreSQL:
--   DROP TABLE IF EXISTS + CREATE TABLE AS is used throughout.

DROP TABLE IF EXISTS silver.measurements;
CREATE TABLE silver.measurements AS
SELECT
    station_id,
    component_id,
    scope_id,
    measurement_date,
    value,
    quality_index,
    source_chunk,
    ingested_at
FROM (
    SELECT
        station_id,
        CAST(component_id AS INTEGER)        AS component_id,
        CAST(scope_id AS INTEGER)            AS scope_id,
        CAST(date_start_raw AS DATE)         AS measurement_date,
        CAST(value AS DOUBLE PRECISION)      AS value,
        CAST(quality_index AS INTEGER)       AS quality_index,
        source_chunk,
        ingested_at,
        ROW_NUMBER() OVER (
            PARTITION BY station_id, component_id, scope_id,
                         CAST(date_start_raw AS DATE)
            ORDER BY ingested_at DESC
        ) AS rn
    FROM bronze.measures
    WHERE value IS NOT NULL
) deduped
WHERE rn = 1;
