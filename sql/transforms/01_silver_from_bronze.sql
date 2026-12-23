-- Silver: cleaned, typed daily measurements.
-- Input : Bronze parquet, exactly as delivered by the UBA API (src/ingest_measures.py)
-- Rules : cast types, take the calendar date of the API timestamp as the
--         measurement date, drop rows without a value, de-duplicate on
--         (station, component, scope, date) keeping the most recently
--         ingested row. Stage 2 note: the Bronze glob covers every chunk
--         parquet of the 2016 to 2025 backfill (all scopes); the scope is
--         part of the key because ozone exists at both the daily scope
--         and the 8 hour maximum scope for the same calendar day.
CREATE OR REPLACE TABLE silver.measurements AS
SELECT
    station_id,
    CAST(component_id AS INTEGER)          AS component_id,
    CAST(scope_id AS INTEGER)              AS scope_id,
    CAST(date_start_raw AS DATE)           AS measurement_date,
    CAST(value AS DOUBLE)                  AS value,
    CAST(quality_index AS INTEGER)         AS quality_index,
    source_chunk,
    ingested_at
FROM read_parquet('{BRONZE_MEASURES}', union_by_name = true)
WHERE value IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY station_id, component_id, scope_id, CAST(date_start_raw AS DATE)
    ORDER BY ingested_at DESC
) = 1;
