# SQL layer

SQL is a first-class layer of this project, not just plumbing inside Python.

## transforms/ (executed by the pipeline)

`src/transform.py` runs the Stage 1 subset; `src/build_warehouse.py` runs
all of them, in order, against the DuckDB warehouse.
They contain the complete Bronze to Silver to Gold logic:

| File | What it does |
|---|---|
| `01_silver_from_bronze.sql` | Type casting, null filtering, de-duplication with a `QUALIFY` window clause |
| `02_dim_station.sql` | Station dimension from Bronze metadata, network mapped to Land |
| `03_dim_component.sql` | Pollutant dimension |
| `04_dim_date.sql` | Calendar dimension generated from the Silver date range |
| `04b_no2_daily_from_hourly.sql` | NO2 daily means derived from the hourly scope (the API has no NO2 daily-mean scope), 75 percent capture rule |
| `05_fact_measurements.sql` | Star schema fact table (daily scope) with dimension key resolution, plus the derived NO2 rows |
| `06_fact_measurements_8h.sql` | Second fact table for the maximum 8 hour scope (O3, CO) |
| `07_watermark.sql` | Incremental-load watermark per component and scope |

The same models are re-implemented as dbt models in `dbt_project/`, which is
how the project demonstrates both hand-written SQL and dbt on one warehouse.

## analytics/ (the dashboard query bank)

22 pure-SQL analytics queries on the Gold star schema. Each file answers one
Power BI dashboard business question and runs as-is in DuckDB. The bank is
deliberately large: SQL is covered to the maximum inside this one project,
there is no separate SQL project.

```bash
duckdb warehouse/air_quality.duckdb < sql/analytics/02_pm10_exceedance_days_by_land.sql
```

Techniques used across the bank: CTEs (including multi-CTE aggregate
self joins), `RANK`, `DENSE_RANK`, `ROW_NUMBER`, `LAG` (including 12 row
same-month year-over-year), rolling `AVG ... OVER`, conditional aggregation
(`SUM(CASE WHEN ...)`), exceedance-day counting against EU limits,
multi-table joins across the star schema, `HAVING` limit checks, `CORR`
correlation over paired monthly series, and `quantile_cont` percentiles.
Since the Stage 2 backfill (2016 to 2025, all core components) all 22
queries return rows on the full warehouse, including 06 (NO2 limit
breaches), 07 (ozone 8 hour peaks) and 13 (PM10 exceedance breaches:
exactly two station-years). The test suite in tests/ asserts this.
