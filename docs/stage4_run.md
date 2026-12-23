# Stage 4 run record, 15 December 2026

Stage 4 ran on the first day of its window (15 to 18 December,
Wednesday 16 December off), following Option 1 from
docs/stage4_preflight.md: user space Java plus pip PySpark plus
standalone Airflow in virtualenvs on this machine, run one after the
other because RAM is tight. Docker Compose stayed validated only.
CI verification moves to Stage 6, keeping the local until Stage 6
push rule. No fallback was needed: PySpark and Airflow both ran for
real, so the Thursday 17 December fallback rule was not triggered.

Environment, all user space, no system packages, reproducible with
scripts/setup_stage4_env.sh:

- Temurin Java 17.0.21.1+2 JRE in .tools/ (gitignored).
- PySpark 3.5.6 in .venv-spark (gitignored).
- Apache Airflow 2.10.5 in .venv-airflow (gitignored), installed
  with the official constraints file for Python 3.12.
- dbt-core 1.12.8 with dbt-duckdb 1.11.1 in the main .venv.

One environment trap worth recording: /tmp on this VM is a 512 MB
tmpfs. pip downloads into the temp dir, so the 317 MB PySpark sdist
truncated silently at first. Pointing TMPDIR at a roomy folder fixed
it; the setup script does this.

## dbt at full scale

- dbt run: 3 models pass (stg_measurements view,
  mart_land_monthly 7,871 rows, mart_station_annual 11,600 rows).
- dbt test: 7 tests pass, 0 warnings, 0 errors.
- dbt docs generate: catalog and manifest written, lineage available
  in dbt_project/target/index.html (generated output, gitignored).
- pytest: 9 passed.

## PySpark run and reconciliation

spark/spark_gold_aggregates.py ran for real under Spark local mode
(local[2], 1 GB driver memory) on the full Silver layer:

- Input: silver measurements parquet, 3,794,443 rows, joined to the
  station dimension.
- Output: data/gold/spark_land_monthly, 5,148 monthly aggregate rows
  per year, month, Land and station type, partitioned by year.
- Reconciliation against the pandas fallback on the same input:
  identical 5,148 keys, measurement counts identical (sum
  3,794,443), exceedance counts identical (sum 744,592), monthly
  means within 0.01 (rounding) on every row.
- Reconciliation against the same aggregate written in SQL on the
  DuckDB warehouse: identical keys, counts and exceedance counts,
  monthly means within 0.01 on every row.

So the Spark job, the pandas fallback and SQL all produce the same
aggregate table. The fallback stays in the repo for machines without
Java, but it is no longer the only verified path.

## Airflow server and DAG run

The DAG was first brought up to full scale: it still pointed at the
Stage 1 PM10 2023 slice tasks, which would have rebuilt the warehouse
from the slice. It now orchestrates the Stage 2 and 3 steps, each
task in the virtualenv that owns its dependencies:

    ingest_metadata >> backfill_bronze >> build_warehouse_sql
                    >> dbt_run >> dbt_test >> spark_gold_aggregates

Standalone Airflow 2.10.5, SequentialExecutor on SQLite, scheduler
running, DAG triggered manually. Recorded run
manual__2026-12-15T10:05:57+00:00, state success, all 6 tasks
success on the recorded attempt:

| Task | Duration | Result |
|---|---|---|
| ingest_metadata | 12.8 s | live UBA API metadata refresh into Bronze |
| backfill_bronze | 2.0 s | 0 new chunks, 840 skipped as done, 0 failed; manifest total 3,914,052 Bronze rows |
| build_warehouse_sql | 120.1 s | full Bronze to Silver to Gold rebuild |
| dbt_run | 12.0 s | 3 models pass |
| dbt_test | 6.4 s | 7 tests pass |
| spark_gold_aggregates | 56.4 s | 5,148 aggregate rows written |

After the DAG rebuild the warehouse counts are identical to Stage 3:
Silver 3,794,443 rows, Gold daily fact 3,966,298, Gold 8 hour fact
1,249,542, total 5,215,840, dim_station 2,404. The tracked
docs/stage2_counts.json did not change.

The Airflow webserver was also started standalone and answered its
/health endpoint with HTTP 200 and a healthy metadatabase status.
Scheduler and webserver were run one after the other, not together,
because RAM is tight on this VM. Both were stopped after the run.

## Docker Compose: validated only, honestly

Docker is not installed on this VM, so docker/docker-compose.yml
was not started. It was parsed as YAML and checked structurally:
4 services (postgres, airflow-init, airflow-webserver,
airflow-scheduler), images postgres:16 and apache/airflow:2.10.3.
The README and the CV bullet say exactly this. Running the compose
stack remains possible on a machine with Docker; the standalone
Airflow run above proves the same DAG without it.

## What this means for the CV bullet

Defensible as written now: orchestrated with Apache Airflow (real
scheduler, recorded DAG run), PySpark aggregation job run and
reconciled against SQL, dbt models and tests green at full scale.
Docker wording must stay at packaged in Docker Compose, validated,
not run. GitHub Actions CI wording waits for Stage 6, when the repo
is pushed on the user's go-ahead.
