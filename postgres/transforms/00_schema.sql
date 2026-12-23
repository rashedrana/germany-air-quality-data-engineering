-- PostgreSQL variant: schema and Bronze staging tables.
--
-- How this differs from the DuckDB version (sql/transforms/):
-- DuckDB reads Bronze straight from parquet files with read_parquet().
-- PostgreSQL has no parquet reader, so Bronze lands in staging tables
-- first. The Python loader (src/ingest_measures.py and src/backfill.py)
-- writes the same columns with psycopg COPY; the staging DDL below
-- matches the parquet schema column for column (verified against the
-- Stage 2 parquet files on 2026-12-07: the measures files carry a
-- date_end_raw column and the stations file carries 21 columns,
-- including station_synonym, the id columns and the street address).
-- All transform logic after this file is identical in meaning to the
-- DuckDB files of the same number; only dialect syntax changes
-- (see postgres/README.md).
--
-- Run order: 00_schema, then 01 to 07 in number order, against a
-- database created for this project, e.g.:
--   createdb air_quality
--   psql -d air_quality -f postgres/transforms/00_schema.sql
--   psql -d air_quality -f postgres/transforms/01_silver_from_bronze.sql
--   ... and so on through 07_watermark.sql

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- Bronze staging: raw API rows, exactly as delivered (nothing cleaned).
-- Loaded by the Python ingestion scripts with COPY; source_chunk and
-- ingested_at are the same audit columns as in the parquet files.
-- Column order matches the parquet files, so COPY ... CSV HEADER works
-- without a column list.
CREATE TABLE IF NOT EXISTS bronze.measures (
    station_id     BIGINT,
    date_start_raw TIMESTAMP,
    component_id   INTEGER,
    scope_id       INTEGER,
    value          DOUBLE PRECISION,
    date_end_raw   TIMESTAMP,
    quality_index  INTEGER,
    source_chunk   TEXT,
    ingested_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS bronze.no2_hourly (
    station_id     BIGINT,
    date_start_raw TIMESTAMP,
    component_id   INTEGER,
    scope_id       INTEGER,
    value          DOUBLE PRECISION,
    date_end_raw   TIMESTAMP,
    quality_index  INTEGER,
    source_chunk   TEXT,
    ingested_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS bronze.stations (
    station_id                 TEXT,
    station_code               TEXT,
    station_name               TEXT,
    station_city               TEXT,
    station_synonym            TEXT,
    station_active_from        TEXT,
    station_active_to          TEXT,
    station_longitude          TEXT,
    station_latitude           TEXT,
    network_id                 TEXT,
    station_setting_id         TEXT,
    station_type_id            TEXT,
    network_code               TEXT,
    network_name               TEXT,
    station_setting_name       TEXT,
    station_setting_short_name TEXT,
    station_type_name          TEXT,
    station_street             TEXT,
    station_street_nr          TEXT,
    station_zip_code           TEXT,
    ingested_at                TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS bronze.components (
    component_id     TEXT,
    component_code   TEXT,
    component_symbol TEXT,
    component_unit   TEXT,
    component_name   TEXT,
    ingested_at      TIMESTAMPTZ
);
