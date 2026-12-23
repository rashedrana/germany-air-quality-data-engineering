# Stage 1 run record (2026-12-04)

Everything below was produced by actually running the code in this repo in
the build VM on 2026-12-04. Commands:

```bash
python -m src.run_pipeline                      # ingest + SQL transforms
python spark/pandas_fallback_aggregates.py      # Spark fallback aggregates
cd dbt_project && dbt run && dbt test           # dbt models and tests
pytest tests/ -q                                # warehouse tests
```

## Slice

PM10 (component 1), daily average (scope 1), calendar year 2023, all
stations, pulled in 12 monthly API chunks.

## Verified row counts

| Layer | Table / file | Rows |
|---|---|---|
| Bronze | measures_pm10_2023.parquet | 136,845 |
| Bronze | stations.parquet | 2,404 |
| Bronze | components.parquet | 12 |
| Bronze | scopes.parquet | 6 |
| Bronze | networks.parquet | 17 |
| Silver | silver.measurements | 134,186 |
| Gold | gold.fact_measurements | 134,186 |
| Gold | gold.dim_station | 2,404 |
| Gold | gold.dim_component | 12 |
| Gold | gold.dim_date | 364 (2023-01-02 to 2023-12-31) |
| Gold | stations with PM10 2023 data | 388 |
| dbt | dbt.mart_station_annual | 388 |
| dbt | dbt.mart_land_monthly | 204 |
| Spark fallback | spark_land_monthly_fallback.parquet | 516 |

Bronze to Silver difference: 2,659 rows removed, all of them null values
delivered by the API. Zero duplicate (station, component, date) rows were
found. Fact row count equals Silver row count, so the star schema joins
lose nothing; tests/test_warehouse.py asserts this.

The Spark fallback aggregate reconciles exactly: its measurement total is
134,186, equal to the Silver row count.

## File sizes (Stage 1 slice)

| File | Size |
|---|---|
| data/bronze/measures_pm10_2023.parquet | 228 KB |
| data/bronze/stations.parquet | 180 KB |
| data/silver/measurements.parquet | 303 KB |
| data/gold/fact_measurements.parquet | 258 KB |
| warehouse/air_quality.duckdb | 2.6 MB |

## Test results

- pytest: 8 passed.
- dbt run: 3 models built (1 staging view, 2 mart tables).
- dbt test: 7 passed (source not-null tests, model not-null tests, one
  singular test asserting no negative concentrations).
- All 22 SQL analytics queries execute against the warehouse. The 19 that
  target the Stage 1 slice return rows (asserted by pytest); query 13
  correctly returns no rows for 2023 (no station passed 35 exceedance
  days), and queries 06 (NO2) and 07 (O3) return no rows until Stage 2
  loads those components.
- Sample verified results, PM10 2023: traffic stations average 15.3 ug/m3
  with 115 exceedance days in total, background stations 11.9 ug/m3 with
  49. Highest annual mean station: Essen Gladbecker Strasse, 23.4 ug/m3.

## What ran, what is blocked, and why

| Piece | Status |
|---|---|
| UBA API ingestion (Python, requests) | Ran live, 12 monthly chunks plus 6 metadata endpoints |
| SQL transforms (DuckDB) | Ran, all 5 files in sql/transforms/ |
| SQL analytics bank | Ran, 22 queries in sql/analytics/ |
| dbt (dbt-duckdb 1.11.1, core 1.12.8) | Ran: dbt run and dbt test green |
| pytest | Ran: 8 passed |
| PySpark job | Blocked in this VM: no Java runtime installed (`java: command not found`), so Spark cannot start. Job is written and syntax checked; the pandas fallback ran and reconciled |
| Apache Airflow | DAG written and syntax checked; the DAG calls the same Python functions that ran here. Airflow itself not installed in this VM and Docker is unavailable, so the server run is Stage 3 |
| Docker compose stack | Compose file written and YAML validated; Docker is not installed in this VM (`docker: command not found`), so the stack was not started here |
