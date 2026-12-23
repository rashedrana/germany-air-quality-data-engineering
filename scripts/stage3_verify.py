"""Stage 3 verification: rebuild already done by src/build_warehouse.

This script reconciles Bronze vs Silver vs Gold per component and year
(programmatic counts, no estimates), runs the full 22-query analytics
bank, and writes docs/stage3_counts.json and
docs/stage3_analytics_results.json. The markdown run record
(docs/stage3_run.md) and docs/headline_findings.md are generated from
those JSON files by scripts/stage3_report.py.

Usage: .venv/bin/python -m scripts.stage3_verify
"""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "air_quality.duckdb"
BRONZE_GLOB = str(ROOT / "data" / "bronze" / "chunks" / "*.parquet")
BRONZE_NO2_GLOB = str(ROOT / "data" / "bronze" / "chunks_no2_hourly" / "*.parquet")


def main() -> dict:
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("SET threads=4")
    out: dict = {"layers": {}, "reconciliation": [], "analytics": {}}

    for schema, table in [("silver", "measurements"),
                          ("silver", "no2_daily_from_hourly"),
                          ("gold", "dim_station"),
                          ("gold", "dim_component"),
                          ("gold", "dim_date"),
                          ("gold", "fact_measurements"),
                          ("gold", "fact_measurements_8h"),
                          ("gold", "etl_watermark")]:
        out["layers"][f"{schema}.{table}"] = con.execute(
            f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]

    # Bronze daily/8h per component, scope, year (recomputed from parquet).
    bronze = con.execute(f"""
        SELECT component_id, scope_id,
               CAST(strftime(CAST(date_start_raw AS DATE), '%Y') AS INTEGER) AS yr,
               COUNT(*) AS rows_, COUNT(*) FILTER (WHERE value IS NULL) AS nulls,
               COUNT(DISTINCT station_id) AS stations
        FROM read_parquet('{BRONZE_GLOB}', union_by_name=true)
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""").fetchall()
    out["bronze_by_component_year"] = [
        {"component_id": r[0], "scope_id": r[1], "year": r[2], "rows": r[3],
         "null_values": r[4], "stations": r[5]} for r in bronze]
    bronze_no2 = con.execute(f"""
        SELECT CAST(strftime(CAST(date_start_raw AS DATE), '%Y') AS INTEGER) AS yr,
               COUNT(*) AS rows_, COUNT(*) FILTER (WHERE value IS NULL) AS nulls,
               COUNT(DISTINCT station_id) AS stations
        FROM read_parquet('{BRONZE_NO2_GLOB}', union_by_name=true)
        GROUP BY 1 ORDER BY 1""").fetchall()
    out["bronze_no2_hourly_by_year"] = [
        {"component_id": 5, "scope_id": 2, "year": r[0], "rows": r[1],
         "null_values": r[2], "stations": r[3]} for r in bronze_no2]

    silver = con.execute("""
        SELECT component_id, scope_id, EXTRACT(year FROM measurement_date) AS yr,
               COUNT(*) AS rows_
        FROM silver.measurements GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""").fetchall()
    out["silver_by_component_year"] = [
        {"component_id": r[0], "scope_id": r[1], "year": int(r[2]), "rows": r[3]}
        for r in silver]
    gold = con.execute("""
        SELECT f.component_key, d.year, COUNT(*) AS rows_
        FROM gold.fact_measurements f JOIN gold.dim_date d ON d.date_key = f.date_key
        GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    out["gold_by_component_year"] = [
        {"component_id": r[0], "year": int(r[1]), "rows": r[2]} for r in gold]
    gold8 = con.execute("""
        SELECT f.component_key, d.year, COUNT(*) AS rows_
        FROM gold.fact_measurements_8h f JOIN gold.dim_date d ON d.date_key = f.date_key
        GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    out["gold_8h_by_component_year"] = [
        {"component_id": r[0], "year": int(r[1]), "rows": r[2]} for r in gold8]

    # Reconciliation: Bronze non-null rows must equal Silver rows per
    # component/scope/year; Silver daily + derived NO2 must equal Gold daily;
    # Silver 8h must equal Gold 8h. Any mismatch is recorded, not hidden.
    silver_map = {(r["component_id"], r["scope_id"], r["year"]): r["rows"]
                  for r in out["silver_by_component_year"]}
    for b in out["bronze_by_component_year"]:
        key = (b["component_id"], b["scope_id"], b["year"])
        expected = b["rows"] - b["null_values"]
        actual = silver_map.get(key)
        out["reconciliation"].append({
            "layer": "bronze_non_null_to_silver",
            "component_id": b["component_id"], "scope_id": b["scope_id"],
            "year": b["year"], "bronze_rows": b["rows"],
            "bronze_nulls": b["null_values"], "expected_silver": expected,
            "silver_rows": actual, "match": actual == expected})
    gold_map = {(r["component_id"], r["year"]): r["rows"]
                for r in out["gold_by_component_year"]}
    no2_rows = con.execute(
        "SELECT EXTRACT(year FROM measurement_date) AS yr, COUNT(*) FROM "
        "silver.no2_daily_from_hourly GROUP BY 1 ORDER BY 1").fetchall()
    no2_map = {int(r[0]): r[1] for r in no2_rows}
    out["silver_no2_daily_by_year"] = [
        {"component_id": 5, "year": y, "rows": n} for y, n in sorted(no2_map.items())]
    for (comp, yr), rows in sorted(gold_map.items()):
        if comp == 5:  # NO2: Gold = derived daily means only
            expected, source = no2_map.get(yr), "derived_no2_daily"
        else:
            expected = silver_map.get((comp, 1, yr))
            source = "silver_daily_scope"
        out["reconciliation"].append({
            "layer": "silver_to_gold_daily", "component_id": comp,
            "year": yr, "expected_gold": expected, "gold_rows": rows,
            "source": source, "match": expected == rows})
    gold8_map = {(r["component_id"], r["year"]): r["rows"]
                 for r in out["gold_8h_by_component_year"]}
    for (comp, yr), rows in sorted(gold8_map.items()):
        expected = silver_map.get((comp, 5, yr))
        out["reconciliation"].append({
            "layer": "silver_to_gold_8h", "component_id": comp,
            "year": yr, "expected_gold": expected, "gold_rows": rows,
            "match": expected == rows})

    # Coverage / watermark.
    cov = con.execute("""
        SELECT MIN(measurement_date), MAX(measurement_date),
               COUNT(DISTINCT measurement_date), COUNT(DISTINCT station_id)
        FROM silver.measurements""").fetchone()
    out["silver_coverage"] = {
        "min_date": str(cov[0]), "max_date": str(cov[1]),
        "distinct_dates": cov[2], "distinct_stations": cov[3]}
    out["watermark"] = [list(r) for r in con.execute(
        "SELECT component_id, scope_id, CAST(max_loaded_date AS VARCHAR), "
        "rows_loaded FROM gold.etl_watermark ORDER BY 1, 2").fetchall()]
    out["gold_fact_total"] = (out["layers"]["gold.fact_measurements"]
                              + out["layers"]["gold.fact_measurements_8h"])

    # Analytics bank: run every query, keep row count, columns and top rows.
    analytics_dir = ROOT / "sql" / "analytics"
    for path in sorted(analytics_dir.glob("*.sql")):
        sql = path.read_text()
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        out["analytics"][path.name] = {
            "rows": len(rows), "columns": cols,
            "top_rows": [[str(v) for v in r] for r in rows[:10]]}
        print(f"{path.name}: {len(rows)} rows", flush=True)

    con.close()
    (ROOT / "docs" / "stage3_counts.json").write_text(json.dumps(out, indent=1))
    mismatches = [r for r in out["reconciliation"] if not r["match"]]
    print(f"layers: {out['layers']}")
    print(f"gold fact total: {out['gold_fact_total']}")
    print(f"reconciliation checks: {len(out['reconciliation'])}, "
          f"mismatches: {len(mismatches)}")
    for m in mismatches:
        print("MISMATCH:", m)
    return out


if __name__ == "__main__":
    main()
