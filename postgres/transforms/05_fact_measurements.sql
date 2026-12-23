-- PostgreSQL variant of sql/transforms/05_fact_measurements.sql.
-- Gold fact: one row per station, component and day, DAILY scope only
-- (scope_id 1). The ozone 8 hour maximum scope lives in its own fact
-- table (06_fact_measurements_8h.sql) so daily analytics never mix two
-- scopes of the same component and day. Foreign keys are resolved
-- against the dimensions; the INNER JOINs also act as a referential
-- check, and tests/test_warehouse.py asserts that the fact row count
-- equals the Silver daily-scope row count, so a silent join loss would
-- fail CI.
--
-- Dialect change vs DuckDB: none in the query itself (standard SQL);
-- only CREATE OR REPLACE TABLE becomes DROP TABLE IF EXISTS +
-- CREATE TABLE AS.

DROP TABLE IF EXISTS gold.fact_measurements;
CREATE TABLE gold.fact_measurements AS
SELECT
    dd.date_key,
    ds.station_key,
    dc.component_key,
    m.value,
    m.quality_index
FROM silver.measurements m
JOIN gold.dim_date      dd ON dd.date = m.measurement_date
JOIN gold.dim_station   ds ON ds.station_key = m.station_id
JOIN gold.dim_component dc ON dc.component_key = m.component_id
WHERE m.scope_id = 1
UNION ALL
-- NO2 daily means derived from the hourly scope
-- (04b_no2_daily_from_hourly.sql): the API publishes no daily-mean
-- scope for NO2, so the derived daily product joins the fact table here.
SELECT
    dd.date_key,
    ds.station_key,
    dc.component_key,
    m.value,
    m.quality_index
FROM silver.no2_daily_from_hourly m
JOIN gold.dim_date      dd ON dd.date = m.measurement_date
JOIN gold.dim_station   ds ON ds.station_key = m.station_id
JOIN gold.dim_component dc ON dc.component_key = m.component_id;
