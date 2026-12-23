-- Gold dimension: measured components (pollutants).
CREATE OR REPLACE TABLE gold.dim_component AS
SELECT
    CAST(component_id AS INTEGER) AS component_key,
    component_code,
    component_symbol,
    component_unit                AS unit,
    component_name
FROM read_parquet('{BRONZE_COMPONENTS}');
