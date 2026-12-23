# Plan: Germany Air Quality Data Engineering

Owner goal: one big flagship data engineering portfolio project for the
CV, with a Power BI dashboard on its Gold star schema. German data only
(UBA Luftdaten API). Decision recorded 2026-12-04: SQL is covered to the
maximum inside THIS project. There is no separate standalone SQL project;
one big project carries every skill mention for the CV.

## Staged timeline, target finish 23 December 2026

| Stage | Dates | Content | Done when |
|---|---|---|---|
| 1 | 4 to 5 Dec | Scaffold, live API verification, working PM10 2023 slice end to end | Bronze, Silver, Gold built and counted; tests green (done 4 Dec, see docs/stage1_run.md) |
| 2 | 6 to 10 Dec | Full multi-year ingestion: core components, daily scope, 2016 to 2025, monthly chunks; ozone 8 hour maximum scope | DONE 5 Dec (a day early): 1,080 chunks, 0 failed; Gold 5,215,840 fact rows (3,966,298 daily + 1,249,542 8h max); watermark table built; see docs/stage2_run.md |
| 3 | 11 to 14 Dec | Gold warehouse at full scale plus the SQL bank completed and verified at scale | DONE 7 Dec (4 days early): Gold rebuilt, 110 reconciliation checks with 0 mismatches, all 22 analytics queries return rows, headline findings recorded in docs/headline_findings.md, DuckDB transforms ported to PostgreSQL and tested for real on PostgreSQL 16.15 with identical counts; see docs/stage3_run.md |
| 4 | 15 to 18 Dec | dbt at scale, Airflow server run, Spark run, Docker stack, CI green on GitHub | DONE 15 Dec (first day of the window): dbt run and test green, Airflow DAG run recorded with all 6 tasks success, Spark aggregates reconciled against SQL and the pandas fallback; Docker Compose validated only (no Docker in the VM); CI verification moved to Stage 6, keeping the local until Stage 6 push rule; see docs/stage4_run.md |
| 5 | 19 to 21 Dec | Power BI package (dataset from Gold, DAX measures, layout spec) plus the web dashboard edition in the portfolio series standard | DONE 17 Dec (pulled forward by the user on 15 Dec so Sunday 20 Dec stays light for the Europe Tourism publish): 20 questions and visual types, slicers for year, Land, station type and component, Data Model page, pipeline page, Power BI package, Excel KPI workbook, notebook, queries.sql; verified locally, nothing pushed or published; see docs/stage5_run.md |
| 6 | 22 to 23 Dec | Final README, CV bullets, repo push and site publish | PREP DONE 22 Dec: verified ready, see docs/stage6_prep.md. Publish 23 Dec at the user's 20 Dec pre-approval, conditional on this prep verifying, which it did |

Wednesdays are off (no work, no commits), matching the user's standing
weekly rhythm; the stage sizes above already absorb the Wednesday gaps
on 9 and 16 December.

## The SQL layer, maximum coverage (decision 2026-12-04)

SQL appears at every layer of this project, as files, not as strings
hidden inside Python:

1. **Transforms (sql/transforms/, 5 files, growing in Stage 2):** the
   complete Bronze to Silver to Gold logic: type casting, null handling,
   de-duplication with QUALIFY, dimension builds, calendar generation,
   fact key resolution. Stage 2 adds: incremental merge SQL, data quality
   check queries, and the exceedance and annual limit materialisations.
2. **Analytics bank (sql/analytics/, 22 queries in Stage 1):** pure SQL
   on the Gold star schema covering CTEs (including multi-CTE aggregate
   self joins in query 17), window functions (RANK, DENSE_RANK,
   ROW_NUMBER, LAG, LAG 12 for same-month year-over-year, rolling
   3 month averages), complex multi-table joins across the star schema,
   conditional aggregations, exceedance-day counting against EU limits
   (queries 02, 13, 19), year-over-year comparisons (10, 16),
   completeness and data quality views (08, 18, 20), correlation (21)
   and percentile distributions (22). Stage 3 re-verifies every query at
   full scale and adds any dashboard question that still lacks a query,
   keeping the bank at 22 or more.
3. **dbt models (dbt_project/):** the reporting marts re-implemented as
   dbt SQL with schema tests, so the project shows hand-written SQL and
   dbt SQL side by side on the same warehouse.
4. **Verification:** tests/test_warehouse.py executes the analytics bank
   against the built warehouse and asserts which queries must return rows
   and which must correctly return none (query 13 on 2023 data).

CV line this supports: "Wrote 25+ production SQL files: medallion
transforms, a 22 query analytics bank (CTEs, window functions, EU limit
checks) and dbt models, all tested in CI."

## Stage details

### Stage 2: full backfill

- Pull all core components (PM10, PM2.5, NO2, O3, SO2, CO) at daily scope,
  2016 to 2025, monthly chunks per component (about 720 requests).
- Add the 8 hour maximum scope for ozone only.
- Target: roughly 8 to 10 million Gold fact rows. Record exact counts per
  component and year in a backfill record next to docs/stage1_run.md.
- Add incremental loading: a watermark table so monthly Airflow runs only
  pull new months instead of rebuilding everything.

As built (5 Dec 2026, docs/stage2_run.md): the API publishes no daily
mean scope for NO2, O3 or CO, so O3 and CO loaded at the 8 hour maximum
scope (their EU regulatory daily product, CO added next to ozone) and
NO2 daily means were derived from 34,784,636 hourly rows. Final Gold:
5,215,840 fact rows, below the 8 to 10 million estimate because active
station counts per component are 80 to 450, not the roughly 450 for
every component the estimate assumed. The estimate is superseded by the
verified counts; the CV bullets below need the same correction before
Stage 6.

### Stage 3: warehouse and SQL at scale

- Rebuild Gold on the full backfill, re-run the whole analytics bank,
  record the headline answers (breach lists, lockdown comparison, Land
  rankings) for the dashboard pages.
- Port the DuckDB transforms to the PostgreSQL variant where the Docker
  stack needs them (standard SQL; DuckDB date functions are the only
  dialect work).

As built (7 Dec 2026, docs/stage3_run.md, docs/headline_findings.md):
rebuild reproduced every Stage 2 total exactly; 110 reconciliation
checks, 0 mismatches; all 22 analytics queries return rows; headline
answers recorded (NO2 mean 25.0 to 15.2 ug/m3, 204 breach
station-years falling to 0 in 2024/2025, 2 PM10 breach station-years,
lockdown NO2 -17 percent vs PM10 -6 percent). PostgreSQL 16 was
installed and the ported transforms were tested on a real server:
every count and headline value identical to DuckDB. One caveat
recorded for the dashboard: the Q04 top-10 needs a 300-day minimum,
because its 2025 top two stations report a single day each.

### Stage 4: dbt, Airflow, Spark, Docker, CI

- Start docker/docker-compose.yml on a Docker host, run the Airflow DAG
  end to end against the PostgreSQL warehouse.
- Run spark/spark_gold_aggregates.py under Spark local mode (needs the
  Java runtime the Stage 1 VM lacks) and reconcile against SQL.
- dbt run and test on the full warehouse; publish dbt docs lineage.
- GitHub Actions CI green on the pushed repo.

As built (15 Dec 2026, docs/stage4_run.md): Option 1 from the
preflight, user space Temurin Java 17 plus PySpark 3.5.6 plus
standalone Airflow 2.10.5, each in its own virtualenv, run
sequentially. dbt run 3 models and dbt test 7 tests green, dbt docs
lineage generated, pytest 9 passed. Spark local mode wrote 5,148
monthly aggregates from 3,794,443 Silver rows, reconciled identical
against SQL and the pandas fallback (means within 0.01). The DAG was
brought up to full scale first (it still pointed at the Stage 1
slice), then a recorded scheduler run finished success with all
6 tasks green, including the full warehouse rebuild, and the
webserver answered /health with HTTP 200. Docker Compose was YAML
validated only, not started, because the VM has no Docker; the CV
bullet says so. CI verification moves to Stage 6 so the local until
Stage 6 push rule holds. The 17 December fallback rule was not
triggered.

### Stage 5: Power BI package and web dashboard

- Power BI package on the Gold star schema following the series standard:
  19 to 20 questions and visual types, slicers for Land, station type,
  component and year, a Data Model page with the star schema diagram, and
  a pipeline page showing the medallion flow, the Airflow DAG and the
  dbt lineage. The 10 questions in README.md are the starting bank; each
  maps to a query in sql/analytics/.

As built (17 Dec 2026, docs/stage5_run.md): pulled forward from the
19 to 21 December window at the user's decision on 15 December, with
Wednesday 16 December off. Web dashboard with 20 questions and 20
visual types, year, Land, station type and component slicers, a
statistics line under every panel, a visible data source panel, a
Data Model page and a Pipeline page. Power BI package with CSV
aggregates at dashboard grain, DAX measures with 2025 check figures
and a four page layout spec. Series artefacts complete: QUESTIONS.md,
sql/queries.sql, notebook, Excel KPI workbook, DATA_DICTIONARY.md,
PIPELINE.md. scripts/verify_stage5.py recounts everything against
the warehouse, all checks pass. Repo stays local, dashboard not
published, Stage 6 waits for the user's explicit go ahead.

### Stage 6: README, CV, publish

- Final recruiter README with verified full-scale numbers.
- Push the repo to GitHub, publish the dashboard inside
  rashedrana.github.io as an internal page with a detailed card, link
  repo, dashboard and (later) the scientific paper together.
- Only on the user's explicit go-ahead. Stages 1 to 5 are local first.

## Design decisions recorded

- station_key is the API station id in Stage 1 (natural key as dimension
  key). If the backfill shows station attribute changes over time, move to
  a surrogate key with a slowly changing dimension in Stage 2.
- Land comes from the operating network (network_name), which is how UBA
  organises the stations. Berlin, Hamburg and Bremen are city states, so
  Land and city coincide there.
- Hourly scopes are excluded from the warehouse by design; daily grain is
  the dashboard grain and keeps the fact table in the millions, not tens
  of millions.
- Cloud and account-based variants (Azure, AWS, Databricks, Snowflake)
  stay parked by the user's decision; nothing in this plan depends on
  them.

## CV bullet points (draft)

- Built an end-to-end data engineering pipeline on the official German
  air quality API (Umweltbundesamt): Python ingestion of 5,215,840 Gold
  fact rows (38.7 million Bronze rows processed, including 34.8 million
  hourly NO2 rows) from 512 stations, 2016 to 2025. (Corrected in Stage
  3: the 8 to 10 million planning estimate was superseded by the
  verified counts.)
- Modelled a medallion warehouse (Bronze, Silver, Gold) with a star
  schema in DuckDB and PostgreSQL; every transform written as versioned
  SQL files.
- Wrote a 22 query pure-SQL analytics bank (CTEs, window functions,
  exceedance-day counting, year-over-year comparisons, EU limit checks)
  that powers the reporting layer, plus dbt models with tests.
- Orchestrated the pipeline with Apache Airflow (recorded DAG run, all
  6 tasks success) and added a PySpark aggregation job for the
  large-grain transforms, reconciled against SQL; packaged the local
  warehouse and Airflow stack in Docker Compose (validated; the build
  VM has no Docker, so the stack itself was not started there).
  pytest throughout; GitHub Actions CI from the Stage 6 push.
- Delivered a Power BI dashboard on the Gold star schema answering 20
  regulatory and public health questions (EU limit breaches, lockdown
  effect, traffic vs background exposure).
