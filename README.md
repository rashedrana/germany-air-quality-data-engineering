# Germany Air Quality: a Data Engineering Pipeline with a Power BI Dashboard

How clean is the air in Germany, station by station, day by day? This project
builds a complete data engineering pipeline on the official air quality
measurements of the Umweltbundesamt (German Federal Environment Agency) and
finishes with a Power BI dashboard on top of a Gold star schema.

Data engineering is the product here. The dashboard is the proof that the
pipeline delivers analysis-ready data.

**Live dashboard:** https://rashedrana.github.io/dashboards/germany-air-quality/
**Repository:** https://github.com/rashedrana/germany-air-quality-data-engineering

## Headline numbers, all verified against the warehouse

- 5,215,840 Gold fact rows (3,966,298 daily plus 1,249,542 maximum
  8 hour), 512 reporting stations, 2016 to 2025, from 38.7 million
  Bronze rows including 34,784,636 hourly NO2 rows.
- 110 reconciliation checks across Bronze, Silver and Gold,
  0 mismatches. All 22 analytics queries return rows.
- NO2 annual mean fell from 25.0 ug/m3 in 2016 to 15.2 in 2025.
  Station-years breaching the EU NO2 annual limit fell from 65 in
  2016 to 0 in 2024 and 2025. Only 2 station-years ever breach the
  PM10 rule of 35 exceedance days.
- Airflow DAG run recorded with all 6 tasks success. PySpark
  aggregates reconciled identical against SQL. dbt run and test
  green. PostgreSQL port tested on a real PostgreSQL 16 server.
- Honest limits: Docker Compose was validated, not run, because the
  build VM has no Docker. GitHub Actions CI runs from the first push
  of this repository; the same test suite passes locally
  (10 passed with data, 1 passed and 9 skipped on a fresh checkout).

## What the pipeline does

```
UBA Luftdaten API v4 (REST, JSON)
        |
        v
BRONZE   raw API responses, flattened to parquet, nothing cleaned
        |
        v
SILVER   cleaned and typed measurements (pure SQL transforms)
        |
        v
GOLD     star schema in a DuckDB warehouse
         fact_measurements + dim_station + dim_component + dim_date
        |
        +--> dbt models and tests (marts for reporting)
        +--> PySpark aggregates for the large-grain transforms
        +--> SQL analytics query bank (sql/analytics/)
        |
        v
Power BI dashboard (Gold star schema as the dataset source)
```

Orchestration: Apache Airflow DAG (extract, Bronze, Silver, Gold, dbt,
Spark). Local server stack: Docker Compose with PostgreSQL and Airflow.

## Skills demonstrated, each as working code

| Skill | Where it lives |
|---|---|
| Python ETL and ELT ingestion from a REST API | `src/ingest_metadata.py`, `src/ingest_measures.py` |
| SQL (transforms) | `sql/transforms/`: the complete Bronze to Silver to Gold logic as .sql files |
| SQL (analytics) | `sql/analytics/`: 22 queries with CTEs, window functions, joins, aggregations, EU limit checks and correlations |
| Data modelling | Star schema with fact and dimension tables, `sql/transforms/02` to `05` |
| Data warehouse, medallion architecture | Bronze, Silver and Gold layers; DuckDB warehouse in `warehouse/` |
| dbt | `dbt_project/`: sources, staging model, two marts, schema and singular tests |
| Apache Airflow | `airflow/dags/uba_air_quality_dag.py`, run for real in Stage 4 (standalone Airflow 2.10.5, recorded DAG run, all 6 tasks success) |
| Apache Spark (PySpark) | `spark/spark_gold_aggregates.py`, run for real in Stage 4 (PySpark 3.5.6, Java 17) and reconciled against SQL; pandas fallback kept for machines without Java |
| PostgreSQL | `postgres/transforms/`: the same Bronze to Silver to Gold logic ported from DuckDB, tested for real on PostgreSQL 16 (Stage 3) |
| Docker | `docker/docker-compose.yml`: PostgreSQL plus Airflow stack, YAML validated; not started in the build VM, which has no Docker |
| Testing and CI | `tests/` (pytest: 9 warehouse tests on the built warehouse, plus a synthetic transform smoke test that CI runs on a fresh checkout), `.github/workflows/ci.yml` |

## Verified results (Stage 2, full backfill 2016 to 2025)

Stage 1 (2026-12-04) was a working PM10 2023 slice. Stage 2 (2026-12-05)
is the full backfill, run and verified end to end:

- 2,404 stations in the dimension (1,177 still active), 12 components,
  6 scopes, 17 networks (the 16 Laender plus UBA).
- Bronze: 3,914,052 daily and 8 hour rows in 960 monthly chunks, plus
  34,784,636 NO2 hourly rows in 120 chunks. Every chunk is checkpointed
  in a manifest, so the pull resumes after an interruption (it did once,
  for real, at chunk 71 of 120). Zero failed chunks.
- Silver: 3,794,443 cleaned measurements, plus 1,421,397 NO2 daily means
  derived from the hourly scope (the API publishes no daily-mean scope
  for NO2, O3 or CO; O3 and CO load as their regulatory maximum 8 hour
  mean instead).
- Gold: 3,966,298 daily fact rows and 1,249,542 maximum 8 hour fact rows,
  5,215,840 fact rows in total, 512 reporting stations, 2016 to 2025.
- dbt run and dbt test: green (3 models, 7 tests). pytest: 9 passed.
  SQL analytics bank: all 22 queries return rows on the full warehouse.
- First findings at full scale: 204 station-years breach the NO2 annual
  limit of 40 ug/m3, worst Stuttgart Am Neckartor 2016 at 81.9 ug/m3.
  Exactly two station-years breach the PM10 rule of 35 exceedance days:
  Stuttgart Am Neckartor 2016 (60 days) and 2017 (43 days).

Full run records with every per-component, per-year count:
`docs/stage1_run.md`, `docs/stage2_run.md` and `docs/stage3_run.md`.

## Verified results (Stage 3, full warehouse rebuild, 2026-12-07)

Stage 3 rebuilt Gold end to end on the full backfill and verified it:

- The rebuild reproduced every Stage 2 layer total exactly
  (5,215,840 Gold fact rows), so the warehouse is deterministic from
  Bronze. Reconciliation: 110 checks (Bronze non-null to Silver,
  Silver to Gold daily, Silver to Gold 8h, per component and year),
  **0 mismatches**. Full tables in `docs/stage3_counts.json`.
- All 22 analytics queries return rows on the full warehouse.
  Headline answers are in `docs/headline_findings.md`: NO2 annual
  mean fell from 25.0 ug/m3 (2016) to 15.2 (2025), a 39 percent drop;
  204 station-years breach the NO2 annual limit, falling from 65 in
  2016 to 0 in 2024 and 2025; only 2 station-years ever breach the
  PM10 35 exceedance-day rule; lockdown spring 2020 cut traffic NO2
  by 17 percent while traffic PM10 fell only 6 percent.
- PostgreSQL port tested for real on PostgreSQL 16.15: all nine
  ported transform files run, and every count and headline value
  matches DuckDB exactly (fact rows 3,966,298 daily plus 1,249,542
  8h; 204 NO2 breaches; 2 PM10 breaches). Full record in
  `postgres/README.md`.
- pytest: 9 passed. dbt run: 3 models pass. dbt test: 7 tests pass.
- One data quality caveat the dashboard must respect: the top-10
  worst stations query ranks by annual mean with no minimum-days
  filter, so its 2025 top two are stations with a single reported
  day; the honest worst 2025 station with real coverage is Essen
  Gladbecker Strasse at 25.2 ug/m3. See `docs/headline_findings.md`.

## Verified results (Stage 4, dbt, Airflow and Spark server runs, 2026-12-15)

Stage 4 installed a user space Java 17 runtime, PySpark 3.5.6 and
standalone Apache Airflow 2.10.5 on this machine (each in its own
virtualenv, reproducible with `scripts/setup_stage4_env.sh`) and ran
everything for real, one piece after the other because RAM is tight:

- dbt run and dbt test green on the full warehouse (3 models,
  7 tests), dbt docs lineage generated. pytest: 9 passed.
- The PySpark job ran under Spark local mode on the full Silver
  layer (3,794,443 rows) and wrote 5,148 monthly aggregates per
  year, month, Land and station type. Reconciled against both the
  pandas fallback and the same aggregate in SQL: identical keys,
  identical measurement counts (sum 3,794,443), identical exceedance
  counts (sum 744,592), monthly means within 0.01 on every row.
- Airflow scheduler run with a recorded DAG run
  (manual__2026-12-15T10:05:57+00:00, state success): all 6 tasks
  success, from live metadata ingestion and the resumable backfill
  check (840 chunks skipped as done, 0 failed) through the full
  warehouse rebuild (120 s), dbt run, dbt test and the Spark job.
  Warehouse counts after the DAG rebuild are identical to Stage 3:
  5,215,840 Gold fact rows. The Airflow webserver also ran standalone
  and answered /health with HTTP 200.
- Docker Compose is validated only, honestly: Docker is not
  installed in this VM, so the compose stack (PostgreSQL 16 plus
  Airflow) was parsed and checked structurally, not started. The
  standalone Airflow run above proves the same DAG without it.
- GitHub Actions CI verification moves to Stage 6, when the repo is
  pushed on the project owner's go-ahead; stages 1 to 5 stay local.

Full record: `docs/stage4_run.md`.

## Data source

Umweltbundesamt, Luftdaten API v4 at luftdaten.umweltbundesamt.de, official
measurements of the Land monitoring networks, daily and hourly scopes from
2016, no API key required. Full source documentation, endpoint inventory
and the API quirks found during the build (midday timestamps, no 1 January
daily row, null delivery) are in `data_source.md`.

## Verified results (Stage 5, Power BI package and web dashboard, 2026-12-17)

Stage 5 built the dashboard edition in the portfolio series standard,
local only, nothing pushed or published:

- Web dashboard in `dashboard/`: 20 questions and 20 visual types,
  slicers for year, Land, station type and component, a statistics
  line under every panel, a visible data source panel, a Data Model
  page with the star schema diagram and a Pipeline page with the
  medallion flow, the Airflow DAG and the dbt lineage. Every panel
  recomputes in the browser from `dashboard/data.json`, built from
  the warehouse with the Gold totals asserted.
- Power BI package in `powerbi/`: dimensions in full plus dashboard
  grain aggregates as CSV (fact_station_annual 15,250 rows,
  fact_land_monthly 24,824, fact_daily_national 21,197), DAX
  measures with 2025 check figures, a four page layout spec and the
  model diagram with relationships.
- Series artefacts: `QUESTIONS.md` (20 questions with verified
  answers), `sql/queries.sql` (the 22 query bank in one file with
  the question map), `notebooks/air_quality_key_numbers.ipynb`,
  `outputs/Air_Quality_KPI_Workbook.xlsx` (8 sheets),
  `DATA_DICTIONARY.md` and `PIPELINE.md`.
- Verification: `scripts/verify_stage5.py` recounts the aggregates,
  CSVs and workbook against the warehouse, all checks pass. Headline
  answers hold: NO2 25.0 to 15.2 ug/m3, 204 breach station years
  falling to 0 in 2024 and 2025, PM10 17.9 to 14.7, only 2 station
  years pass the 35 day PM10 rule.

Full record: `docs/stage5_run.md`. Publishing the dashboard and
pushing the repo stay in Stage 6, only on the project owner's
explicit go ahead.

## Dashboard questions

The Gold star schema is the dataset. The 10 starting questions were:

1. Which traffic stations breach the NO2 annual limit of 40 ug/m3, and how
   has the list changed since 2016?
2. How many PM10 exceedance days (over 50 ug/m3) does each Land record per
   year, and which stations pass the 35 day EU allowance?
3. What did the spring 2020 lockdown do to NO2 and PM10 at traffic stations
   compared with background stations?
4. How much worse is roadside air than background air, by Land and year?
5. Where are the ozone summer peaks, and do rural stations peak when city
   stations do not?
6. Which are the 10 worst stations in Germany each year, and are they
   always the same ones?
7. How complete is the reporting: which stations miss the most days?
8. Is German air actually getting cleaner? Annual means 2016 to today,
   per component and Land.
9. Weekend effect: how much lower are traffic pollutants on weekends?
10. Seasonality: winter PM10 against summer ozone, month by month.

The SQL behind every one of these questions exists in the 22 query
bank in `sql/analytics/` and runs against the warehouse today. Stage 5
expanded the bank to the 20 dashboard questions in `QUESTIONS.md`,
each mapped to its query at the top of `sql/queries.sql`. SQL is
covered to the maximum inside this project on purpose: transforms at
every layer plus the full analytics bank, so there is no separate SQL
project.

## Run it yourself

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.run_pipeline     # Stage 1 slice: ingest and build
# Stage 2 full backfill (resumable, checkpointed per chunk):
.venv/bin/python -m src.backfill           # 960 daily and 8h chunks, 2016 to 2025
.venv/bin/python -m src.ingest_no2_hourly  # 120 hourly chunks for the NO2 derivation
.venv/bin/python -m src.build_warehouse    # Bronze to Silver to Gold at full scale
.venv/bin/pytest tests/ -q               # warehouse tests
.venv/bin/python scripts/build_stage5.py          # dashboard data and Power BI CSVs
.venv/bin/python scripts/build_stage5_outputs.py  # Excel workbook, notebook, queries.sql
.venv/bin/python scripts/verify_stage5.py         # recount everything against Gold
cd dbt_project && ../.venv/bin/dbt run --profiles-dir . && ../.venv/bin/dbt test --profiles-dir .
# any analytics query, back in the project root:
.venv/bin/python -c "import duckdb; print(duckdb.connect('warehouse/air_quality.duckdb', read_only=True).execute(open('sql/analytics/02_pm10_exceedance_days_by_land.sql').read()).fetchall())"
```

## Project plan

Stages 1 to 3 (done): scaffold, live API verification, working slice,
full 2016 to 2025 backfill with a checkpointed, resumable pipeline,
Gold rebuild with 110 reconciliation checks and 0 mismatches,
headline findings recorded, and the DuckDB transforms ported to
PostgreSQL and tested on a real PostgreSQL 16 server.
Stage 4 (done 2026-12-15): dbt, Airflow and Spark server runs
verified, Docker Compose validated only, CI verification moved to
Stage 6. Stage 5 (done 2026-12-17, pulled forward from 19 to 21
December so the Europe Tourism publish day stays light): Power BI
package and web dashboard built and verified locally. Stage 6
prepared 22 December 2026 and verified ready: final README, CV
bullets in CV_BULLETS.md, fresh checkout test run green. Publish
(repo push plus dashboard page on rashedrana.github.io) follows on
23 December 2026 at the project owner's approval.
