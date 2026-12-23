"""Stage 2 warehouse build: Bronze chunks -> Silver -> Gold (full backfill).

Executes the versioned SQL transforms in sql/transforms/ against every
chunk parquet written by src/backfill.py, exports parquet copies of every
layer, and writes exact per-component / per-year row counts for Bronze,
Silver and Gold to docs/stage2_counts.json (the source of
docs/stage2_run.md).

Usage: python -m src.build_warehouse
"""
import json
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import (BRONZE_DIR, GOLD_DIR, SILVER_DIR, SQL_DIR,
                        WAREHOUSE_DB, WAREHOUSE_DIR)

TRANSFORMS = [
    "01_silver_from_bronze.sql",
    "02_dim_station.sql",
    "03_dim_component.sql",
    "04_dim_date.sql",
    "04b_no2_daily_from_hourly.sql",
    "05_fact_measurements.sql",
    "06_fact_measurements_8h.sql",
    "07_watermark.sql",
]


def run() -> dict:
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    chunk_glob = str(BRONZE_DIR / "chunks" / "*.parquet")
    placeholders = {
        "{BRONZE_MEASURES}": chunk_glob,
        "{BRONZE_NO2_HOURLY}": str(BRONZE_DIR / "chunks_no2_hourly" / "*.parquet"),
        "{BRONZE_STATIONS}": str(BRONZE_DIR / "stations.parquet"),
        "{BRONZE_COMPONENTS}": str(BRONZE_DIR / "components.parquet"),
    }
    con = duckdb.connect(str(WAREHOUSE_DB))
    con.execute("SET threads=4")
    con.execute("CREATE SCHEMA IF NOT EXISTS silver")
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    for name in TRANSFORMS:
        sql = (SQL_DIR / "transforms" / name).read_text()
        for k, v in placeholders.items():
            sql = sql.replace(k, v)
        con.execute(sql)
        print(f"executed sql/transforms/{name}", flush=True)

    counts = {"layers": {}, "bronze_by_component_year": [],
              "bronze_no2_hourly_by_year": [],
              "silver_by_component_year": [], "gold_by_component_year": [],
              "gold_8h_by_component_year": []}
    for schema, table in [("silver", "measurements"),
                          ("silver", "no2_daily_from_hourly"),
                          ("gold", "dim_station"),
                          ("gold", "dim_component"), ("gold", "dim_date"),
                          ("gold", "fact_measurements"),
                          ("gold", "fact_measurements_8h")]:
        counts["layers"][f"{schema}.{table}"] = con.execute(
            f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]

    hourly_glob = str(BRONZE_DIR / "chunks_no2_hourly" / "*.parquet")
    hourly_rows = con.execute(f"""
        SELECT CAST(strftime(CAST(date_start_raw AS DATE), '%Y') AS INTEGER) AS yr,
               COUNT(*) AS rows_, COUNT(*) FILTER (WHERE value IS NULL) AS nulls,
               COUNT(DISTINCT station_id) AS stations
        FROM read_parquet('{hourly_glob}', union_by_name=true)
        GROUP BY 1 ORDER BY 1""").fetchall()
    counts["bronze_no2_hourly_by_year"] = [
        {"component_id": 5, "scope_id": 2, "year": r[0], "rows": r[1],
         "null_values": r[2], "stations": r[3]} for r in hourly_rows]

    bronze_rows = con.execute(f"""
        SELECT component_id, scope_id,
               CAST(strftime(CAST(date_start_raw AS DATE), '%Y') AS INTEGER) AS yr,
               COUNT(*) AS rows_, COUNT(*) FILTER (WHERE value IS NULL) AS nulls,
               COUNT(DISTINCT station_id) AS stations
        FROM read_parquet('{chunk_glob}', union_by_name=true)
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""").fetchall()
    counts["bronze_by_component_year"] = [
        {"component_id": r[0], "scope_id": r[1], "year": r[2], "rows": r[3],
         "null_values": r[4], "stations": r[5]} for r in bronze_rows]

    silver_rows = con.execute("""
        SELECT component_id, scope_id, EXTRACT(year FROM measurement_date) AS yr,
               COUNT(*) AS rows_
        FROM silver.measurements GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""").fetchall()
    counts["silver_by_component_year"] = [
        {"component_id": r[0], "scope_id": r[1], "year": int(r[2]), "rows": r[3]}
        for r in silver_rows]

    gold_rows = con.execute("""
        SELECT f.component_key, d.year, COUNT(*) AS rows_
        FROM gold.fact_measurements f JOIN gold.dim_date d ON d.date_key = f.date_key
        GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    counts["gold_by_component_year"] = [
        {"component_id": r[0], "year": int(r[1]), "rows": r[2]} for r in gold_rows]

    gold8_rows = con.execute("""
        SELECT f.component_key, d.year, COUNT(*) AS rows_
        FROM gold.fact_measurements_8h f JOIN gold.dim_date d ON d.date_key = f.date_key
        GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    counts["gold_8h_by_component_year"] = [
        {"component_id": r[0], "year": int(r[1]), "rows": r[2]} for r in gold8_rows]

    coverage = con.execute("""
        SELECT MIN(measurement_date), MAX(measurement_date),
               COUNT(DISTINCT measurement_date), COUNT(DISTINCT station_id)
        FROM silver.measurements""").fetchone()
    counts["silver_coverage"] = {
        "min_date": str(coverage[0]), "max_date": str(coverage[1]),
        "distinct_dates": coverage[2], "distinct_stations": coverage[3]}

    con.execute(f"COPY silver.measurements TO '{SILVER_DIR / 'measurements.parquet'}' (FORMAT PARQUET)")
    con.execute(f"COPY silver.no2_daily_from_hourly TO '{SILVER_DIR / 'no2_daily_from_hourly.parquet'}' (FORMAT PARQUET)")
    for table in ["dim_station", "dim_component", "dim_date",
                  "fact_measurements", "fact_measurements_8h"]:
        con.execute(f"COPY gold.{table} TO '{GOLD_DIR / (table + '.parquet')}' (FORMAT PARQUET)")
    con.close()
    out = Path(__file__).resolve().parents[1] / "docs" / "stage2_counts.json"
    out.write_text(json.dumps(counts, indent=1))
    for k, v in counts["layers"].items():
        print(f"{k}: {v} rows")
    print(f"counts written to {out}")
    return counts


if __name__ == "__main__":
    run()
