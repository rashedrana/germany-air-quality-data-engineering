-- PostgreSQL variant of sql/transforms/03_dim_component.sql.
-- Gold dimension: measured components (pollutants).
--
-- Dialect change vs DuckDB: read_parquet('{BRONZE_COMPONENTS}')
-- becomes the bronze.components staging table (see 00_schema.sql).
-- Everything else is standard SQL and identical.

DROP TABLE IF EXISTS gold.dim_component;
CREATE TABLE gold.dim_component AS
SELECT
    CAST(component_id AS INTEGER) AS component_key,
    component_code,
    component_symbol,
    component_unit                AS unit,
    component_name
FROM bronze.components;
