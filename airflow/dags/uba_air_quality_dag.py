"""Airflow DAG: UBA air quality pipeline, full 2016 to 2025 warehouse.

Orchestrates the same steps Stages 2 and 3 ran directly, in dependency
order:

    ingest_metadata >> backfill_bronze >> build_warehouse (SQL transforms)
                    >> dbt_run >> dbt_test >> spark_aggregates

Each task runs in the project virtualenv that owns its dependencies
(.venv for ingestion, warehouse and dbt, .venv-spark for PySpark), so
the Airflow environment itself stays clean. The backfill task is
resumable: chunks already recorded as done in the Stage 2 manifest are
skipped, so a monthly run only pulls what is missing. The CO 8 hour
maximum and NO2 hourly Bronze chunks from Stage 2 are inputs to the
warehouse build as they stand.

Local standalone run (Stage 4, no Docker needed):
    AIRFLOW_HOME=$PWD/.airflow .venv-airflow/bin/airflow db migrate
    AIRFLOW_HOME=$PWD/.airflow .venv-airflow/bin/airflow scheduler
    AIRFLOW_HOME=$PWD/.airflow .venv-airflow/bin/airflow dags trigger uba_air_quality_daily

Docker variant: see docker/docker-compose.yml.
"""
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
VENV = PROJECT_ROOT / ".venv" / "bin"
SPARK_VENV = PROJECT_ROOT / ".venv-spark" / "bin"

default_args = {
    "owner": "rashedrana",
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}

with DAG(
    dag_id="uba_air_quality_daily",
    description="UBA Luftdaten API to Bronze, Silver, Gold star schema, dbt marts, Spark aggregates",
    start_date=datetime(2026, 12, 1),
    schedule="@monthly",
    catchup=False,
    default_args=default_args,
    tags=["data-engineering", "uba", "air-quality"],
) as dag:

    ingest_metadata = BashOperator(
        task_id="ingest_metadata",
        bash_command=f"cd {PROJECT_ROOT} && {VENV}/python -m src.ingest_metadata",
    )

    backfill_bronze = BashOperator(
        task_id="backfill_bronze",
        bash_command=f"cd {PROJECT_ROOT} && {VENV}/python -m src.backfill",
    )

    build_warehouse = BashOperator(
        task_id="build_warehouse_sql",
        bash_command=f"cd {PROJECT_ROOT} && {VENV}/python -m src.build_warehouse",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {PROJECT_ROOT}/dbt_project && {VENV}/dbt run --profiles-dir ."
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {PROJECT_ROOT}/dbt_project && {VENV}/dbt test --profiles-dir ."
        ),
    )

    spark_aggregates = BashOperator(
        task_id="spark_gold_aggregates",
        bash_command=(
            f"cd {PROJECT_ROOT} && "
            'export JAVA_HOME="${JAVA_HOME:-$(ls -d '
            + str(PROJECT_ROOT)
            + '/.tools/jdk-*-jre 2>/dev/null | head -1)}" && '
            f"{SPARK_VENV}/python spark/spark_gold_aggregates.py"
        ),
    )

    (
        ingest_metadata
        >> backfill_bronze
        >> build_warehouse
        >> dbt_run
        >> dbt_test
        >> spark_aggregates
    )
