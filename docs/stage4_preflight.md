# Stage 4 preflight, checked 12 December 2026

Stage 4 is planned for 15 to 18 December 2026 (Wednesday 16 December
off), target finish for the whole project 23 December 2026. Checked
ahead of time so the stage does not start with a surprise.

## What can run in this VM

- dbt: yes. dbt-core 1.12.8 and dbt-duckdb are in the project venv,
  and warehouse/air_quality.duckdb is present. A full dbt run and
  test on the Gold warehouse is possible as planned.
- The pipeline task functions behind the Airflow DAG: yes, they are
  the same src functions Stages 1 to 3 already ran directly.

## What cannot run in this VM as things stand

- Apache Airflow server: no airflow installed, and no Docker to run
  docker/docker-compose.yml (docker: command not found). The DAG
  file imports airflow, so it cannot even be imported here.
- PySpark job: no Java runtime (java: command not found) and no
  pyspark in the venv. spark/pandas_fallback_aggregates.py produces
  the identical aggregate table and was verified in Stage 1.
- Docker stack: compose file is YAML validated only, never started.

## One contradiction in PLAN.md to settle before Stage 4

Stage 4 says "CI green on GitHub", but Stage 6 says stages 1 to 5
stay local and the repo push happens only on the user's explicit
go-ahead. Both cannot hold. Either the push moves earlier, or CI
verification moves to Stage 6.

## Options

1. Try a user space Java runtime plus pip pyspark and a standalone
   Airflow install in the venv, so the real Spark job and a real
   DAG run happen here. Docker stack stays compose validated only.
2. Keep the honest fallbacks: dbt run for real, DAG task functions
   run directly, pandas fallback aggregates reconciled against SQL,
   and the README says exactly that. No claim that Airflow, Spark or
   Docker ran when they did not.
3. Run the Docker stack on the user's Windows PC, where Docker
   Desktop can start PostgreSQL and Airflow from the compose file.

The CV bullet draft in PLAN.md must match whichever option is
chosen, so every line stays defensible.
