-- PostgreSQL variant of sql/transforms/07_watermark.sql.
-- Gold bookkeeping: incremental-load watermark (Stage 2).
-- One row per component and scope with the newest measurement date
-- loaded into Silver and the build timestamp. Scheduled Airflow runs
-- read this table to pull only months after max_loaded_date instead of
-- rebuilding the whole backfill.
--
-- Dialect change vs DuckDB: now() is the same in both dialects.
-- Only CREATE OR REPLACE TABLE becomes DROP TABLE IF EXISTS +
-- CREATE TABLE AS.

DROP TABLE IF EXISTS gold.etl_watermark;
CREATE TABLE gold.etl_watermark AS
SELECT
    component_id,
    scope_id,
    MAX(measurement_date) AS max_loaded_date,
    COUNT(*)              AS rows_loaded,
    now()                 AS built_at
FROM silver.measurements
GROUP BY component_id, scope_id
UNION ALL
-- NO2 arrives as hourly scope 2 and is derived to daily means; its
-- watermark tracks the derived daily table.
SELECT
    component_id,
    2                     AS scope_id,
    MAX(measurement_date) AS max_loaded_date,
    COUNT(*)              AS rows_loaded,
    now()                 AS built_at
FROM silver.no2_daily_from_hourly
GROUP BY component_id;
