# PostgreSQL variant of the transforms

The same Bronze to Silver to Gold logic as `sql/transforms/`, written
for PostgreSQL 16 instead of DuckDB. The warehouse is engine-agnostic
by design: every transform exists in both dialects, with the same table
names, the same keys and the same row counts.

## Why two dialects

- DuckDB is the local warehouse: it reads the Bronze parquet files
  directly, which makes the pipeline runnable with no server.
- PostgreSQL is the server warehouse the Docker stack
  (`docker/docker-compose.yml`) runs. Stage 4 starts Airflow against
  this variant.

## Files

| File | Does |
|---|---|
| `transforms/00_schema.sql` | Schemas and Bronze staging tables (column order matches the parquet files) |
| `transforms/01_silver_from_bronze.sql` | Silver measurements (de-duplicated, typed) |
| `transforms/02_dim_station.sql` | Gold dim_station |
| `transforms/03_dim_component.sql` | Gold dim_component |
| `transforms/04_dim_date.sql` | Gold dim_date (generated calendar) |
| `transforms/04b_no2_daily_from_hourly.sql` | Silver NO2 daily means from hourly scope |
| `transforms/05_fact_measurements.sql` | Gold fact_measurements (daily scope) |
| `transforms/06_fact_measurements_8h.sql` | Gold fact_measurements_8h (8 hour maximum scope) |
| `transforms/07_watermark.sql` | Gold etl_watermark (incremental-load bookkeeping) |

## Dialect differences (DuckDB vs PostgreSQL)

| Feature | DuckDB | PostgreSQL |
|---|---|---|
| Bronze input | `read_parquet('{BRONZE_MEASURES}')` reads parquet directly | No parquet reader: Bronze lands in staging tables (`bronze.measures`, `bronze.no2_hourly`, `bronze.stations`, `bronze.components`), loaded by the Python ingestion scripts with `COPY` |
| Replace a table | `CREATE OR REPLACE TABLE x AS ...` | `DROP TABLE IF EXISTS x; CREATE TABLE x AS ...` |
| De-duplication filter | `QUALIFY ROW_NUMBER() OVER (...) = 1` | Subquery with `ROW_NUMBER()` and `WHERE rn = 1` (`QUALIFY` does not exist) |
| Safe cast | `TRY_CAST(x AS DOUBLE)` returns NULL on bad input | No `TRY_CAST`: `CAST(NULLIF(x, '') AS DOUBLE PRECISION)`; a genuinely non-numeric value fails loudly at load time instead of silently becoming NULL (documented trade-off) |
| Date series | `unnest(generate_series(a, b, INTERVAL 1 DAY))` | `generate_series(a, b, INTERVAL '1 day')` already returns one row per day |
| Date formatting | `strftime(d, '%Y%m%d')`, `strftime(d, '%B')`, `strftime(d, '%A')` | `to_char(d, 'YYYYMMDD')`, `TRIM(to_char(d, 'Month'))`, `TRIM(to_char(d, 'Day'))` (`to_char` pads names with spaces) |
| Current timestamp | `now()` | `now()` (same) |
| Window functions, CTEs, `EXTRACT`, `HAVING` | Same | Same |

The analytics bank (`sql/analytics/`) is standard SQL (window
functions, CTEs, conditional aggregation) and runs unchanged on
PostgreSQL except for the queries that use DuckDB `strftime` on the
date dimension; those need `to_char` in the same way as
`04_dim_date.sql`. Porting the analytics bank is Stage 4 work.

## How to run it

```bash
# Start PostgreSQL 16 (Ubuntu: apt install postgresql, or the Docker
# stack in docker/docker-compose.yml). Then:
createdb air_quality
for f in postgres/transforms/*.sql; do
  psql -d air_quality -v ON_ERROR_STOP=1 -f "$f"
done
# Load Bronze with COPY before running 01 (the ingestion scripts do
# this with psycopg COPY; see 00_schema.sql for the staging DDL):
psql -d air_quality -c "\COPY bronze.stations FROM 'stations.csv' CSV HEADER"
psql -d air_quality -c "\COPY bronze.measures FROM 'measures.csv' CSV HEADER"
```

## Test record (Stage 3, 2026-12-07)

Tested for real on PostgreSQL 16.15 (Ubuntu) in this VM: a local
server was started, the staging tables were loaded from CSV exports
of the DuckDB warehouse (PM10 2023 Bronze slice, NO2 hourly January
2023 slice, full Silver tables, full station and component
dimensions), and all nine transform files were executed in order.

Results, all identical to the DuckDB warehouse:

| Check | PostgreSQL | DuckDB |
|---|---|---|
| 01 Silver from Bronze, PM10 2023 slice | 134,186 rows | 134,186 rows |
| 04b NO2 daily means, January 2023 | 12,250 rows | 12,250 rows |
| Silver measurements loaded | 3,794,443 rows | 3,794,443 rows |
| Silver NO2 daily loaded | 1,421,397 rows | 1,421,397 rows |
| gold.dim_station / dim_component / dim_date | 2,404 / 12 / 3,652 | 2,404 / 12 / 3,652 |
| gold.fact_measurements | 3,966,298 rows | 3,966,298 rows |
| gold.fact_measurements_8h | 1,249,542 rows | 1,249,542 rows |
| gold.etl_watermark | 6 rows | 6 rows |
| Null or negative fact values | 0 | 0 |
| Fact rows with no station dimension row | 0 | 0 |
| NO2 annual-limit breaches (query 06 logic) | 204 station-years | 204 station-years |
| PM10 35-day breaches (query 13 logic) | 2 (60 and 43 days) | 2 (60 and 43 days) |
| National NO2 annual mean 2016 / 2025 | 25.0 / 15.2 ug/m3 | 25.0 / 15.2 ug/m3 |

The test server was a throwaway instance (data directory under
/var/lib/postgresql, removed after the run); the ported SQL files in
this folder are the durable deliverable, and the Docker stack in
`docker/` runs the same files against its own PostgreSQL service in
Stage 4.
