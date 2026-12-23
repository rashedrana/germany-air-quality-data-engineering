"""Bronze -> Silver -> Gold transforms.

All transformation logic lives in versioned SQL files under sql/transforms/;
this module only executes them against the DuckDB warehouse, in order, and
exports parquet copies of every layer for Spark, dbt and inspection.

This is the Stage 1 slice path (PM10 daily, one year). The full backfill
build is src/build_warehouse.py, which also derives the NO2 daily means
from the hourly scope (04b) before the fact table is built. The slice has
no hourly ingest, so an empty silver.no2_daily_from_hourly table is created
when none exists yet, which keeps 05_fact_measurements.sql runnable on a
fresh warehouse. An existing table from the full build is left untouched.
"""
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import BRONZE_DIR, GOLD_DIR, SILVER_DIR, SQL_DIR, WAREHOUSE_DB, WAREHOUSE_DIR, SLICE_YEAR

TRANSFORMS = [
    "01_silver_from_bronze.sql",
    "02_dim_station.sql",
    "03_dim_component.sql",
    "04_dim_date.sql",
    "05_fact_measurements.sql",
    "06_fact_measurements_8h.sql",
]

# Same columns as sql/transforms/04b_no2_daily_from_hourly.sql produces.
EMPTY_NO2_DAILY = """
CREATE TABLE IF NOT EXISTS silver.no2_daily_from_hourly (
    station_id INTEGER,
    component_id INTEGER,
    scope_id INTEGER,
    measurement_date DATE,
    value DOUBLE,
    quality_index INTEGER,
    source_chunk VARCHAR,
    ingested_at TIMESTAMP,
    hours_reported BIGINT
)
"""


def run(bronze_dir=None, warehouse_db=None, silver_dir=None, gold_dir=None) -> dict:
    bronze_dir = Path(bronze_dir) if bronze_dir else BRONZE_DIR
    warehouse_db = Path(warehouse_db) if warehouse_db else WAREHOUSE_DB
    silver_dir = Path(silver_dir) if silver_dir else SILVER_DIR
    gold_dir = Path(gold_dir) if gold_dir else GOLD_DIR
    warehouse_db.parent.mkdir(parents=True, exist_ok=True)
    silver_dir.mkdir(parents=True, exist_ok=True)
    gold_dir.mkdir(parents=True, exist_ok=True)
    placeholders = {
        "{BRONZE_MEASURES}": str(bronze_dir / f"measures_pm10_{SLICE_YEAR}.parquet"),
        "{BRONZE_STATIONS}": str(bronze_dir / "stations.parquet"),
        "{BRONZE_COMPONENTS}": str(bronze_dir / "components.parquet"),
    }
    con = duckdb.connect(str(warehouse_db))
    con.execute("CREATE SCHEMA IF NOT EXISTS silver")
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    con.execute(EMPTY_NO2_DAILY)
    for name in TRANSFORMS:
        sql = (SQL_DIR / "transforms" / name).read_text()
        for k, v in placeholders.items():
            sql = sql.replace(k, v)
        con.execute(sql)
        print(f"executed sql/transforms/{name}")
    counts = {}
    for schema, table in [("silver", "measurements"), ("gold", "dim_station"),
                          ("gold", "dim_component"), ("gold", "dim_date"),
                          ("gold", "fact_measurements"),
                          ("gold", "fact_measurements_8h")]:
        counts[f"{schema}.{table}"] = con.execute(
            f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]
    # Parquet exports of every layer
    con.execute(f"COPY silver.measurements TO '{silver_dir / 'measurements.parquet'}' (FORMAT PARQUET)")
    for table in ["dim_station", "dim_component", "dim_date",
                  "fact_measurements", "fact_measurements_8h"]:
        con.execute(f"COPY gold.{table} TO '{gold_dir / (table + '.parquet')}' (FORMAT PARQUET)")
    con.close()
    for k, v in counts.items():
        print(f"{k}: {v} rows")
    return counts


if __name__ == "__main__":
    run()
