# ETL Pipeline: Germany Air Quality

How the Gold warehouse, the dashboard aggregates in
`dashboard/data.json`, the Power BI CSVs and the Excel KPI workbook
are built from the UBA Luftdaten API. The visual version of this page
is `dashboard/pipeline.html`.

## Source

Umweltbundesamt (German Federal Environment Agency), Luftdaten API v4
at luftdaten.umweltbundesamt.de. Official measurements of the 16 Land
monitoring networks plus the UBA network. Free access, no account, no
API key. Endpoint inventory and API quirks are in `data_source.md`.
Attribution: Source: Umweltbundesamt (German Federal Environment
Agency), https://www.umweltbundesamt.de/daten/luft/luftdaten

## Medallion layers

| Layer | Content | Rows | Built by |
|---|---|---|---|
| Bronze | Raw API responses flattened to parquet, monthly chunks, checkpoint manifest | 3,914,052 daily and 8 hour rows in 960 chunks, plus 34,784,636 hourly NO2 rows in 120 chunks | `src/backfill.py`, `src/ingest_no2_hourly.py`, `src/ingest_metadata.py` |
| Silver | Cleaned and typed measurements, nulls dropped and counted, NO2 daily means derived from hourly | 3,794,443 measurements plus 1,421,397 derived NO2 daily means | SQL in `sql/transforms/`, run by `src/build_warehouse.py` |
| Gold | Star schema: fact_measurements, fact_measurements_8h, dim_station, dim_component, dim_date, plus a watermark table for incremental monthly runs | 5,215,840 fact rows, 512 daily reporting stations, 524 in either scope | SQL in `sql/transforms/` |

Zero failed chunks in the backfill. The pull resumed after a real
interruption at chunk 71 of 120, which is what the manifest is for.

## Orchestration and the other engines

- **Apache Airflow** (`airflow/dags/uba_air_quality_dag.py`):
  ingest_metadata, backfill_bronze, build_warehouse_sql, dbt_run,
  dbt_test, spark_gold_aggregates. Recorded scheduler run on
  15 December 2026, all 6 tasks success, full warehouse rebuild
  inside the DAG, counts identical afterwards. Full record in
  `docs/stage4_run.md`.
- **dbt** (`dbt_project/`): sources on the Gold and Silver schemas,
  staging view stg_measurements, marts mart_land_monthly (7,871 rows)
  and mart_station_annual (11,600 rows). dbt run 3 models pass, dbt
  test 7 tests pass, lineage docs generated.
- **PySpark** (`spark/spark_gold_aggregates.py`): monthly aggregates
  per year, month, Land and station type from the Silver layer,
  5,148 rows. Reconciled identical against SQL and the pandas
  fallback: same keys, same measurement counts (3,794,443), same
  exceedance counts (744,592), means within 0.01.
- **PostgreSQL** (`postgres/`): the DuckDB transforms ported and
  tested on a real PostgreSQL 16 server, every count identical.
- **Docker Compose** (`docker/docker-compose.yml`): PostgreSQL 16
  plus Airflow, YAML validated only. The build machine has no
  Docker, so the stack was not started there. The standalone Airflow
  run proves the same DAG without it.

## Stage 5 outputs

```bash
.venv/bin/python scripts/build_stage5.py          # dashboard/data.json, powerbi/data CSVs, docs/stage5_numbers.json
.venv/bin/python scripts/build_stage5_outputs.py  # Excel KPI workbook, notebook, sql/queries.sql
.venv/bin/python scripts/verify_stage5.py         # independent recount against the warehouse
```

`build_stage5.py` asserts the Gold totals (5,215,840 fact rows, 512
daily reporting stations) and the aggregate sums before writing
anything, so a drifted warehouse fails the build instead of quietly
publishing wrong numbers. The web dashboard computes every panel in
the browser from `dashboard/data.json`. The Power BI package in
`powerbi/` rebuilds the same 20 questions from the CSVs with DAX.

## Verification record

- 110 reconciliation checks between layers, per component and year,
  0 mismatches. A full rebuild reproduces every total exactly.
- All 22 analytics queries in `sql/analytics/` return rows on the
  full warehouse. Combined copy with the dashboard question map:
  `sql/queries.sql`.
- pytest 9 passed. dbt test 7 passed.
- Headline findings with the data quality caveats the dashboard must
  respect: `docs/headline_findings.md`.
