"""Stage 5 verification: recount the dashboard aggregates, Power BI CSVs
and Excel workbook against the Gold warehouse, independently of the
build scripts.

Run from the project root:
    .venv/bin/python scripts/verify_stage5.py

Exit code 0 means every check passed.
"""
import csv
import json
import os
import sys
import duckdb
from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
failures = []

def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}")
    if not ok:
        failures.append(name)

con = duckdb.connect("warehouse/air_quality.duckdb", read_only=True)
fact_daily = con.execute("SELECT COUNT(*) FROM gold.fact_measurements").fetchone()[0]
fact_8h = con.execute("SELECT COUNT(*) FROM gold.fact_measurements_8h").fetchone()[0]
check("gold fact total", fact_daily + fact_8h, 5215840)
check("daily reporting stations", con.execute(
    "SELECT COUNT(DISTINCT station_key) FROM gold.fact_measurements").fetchone()[0], 512)

with open("dashboard/data.json") as fh:
    data = json.load(fh)
check("data.json monthly measurement sum",
      sum(r[6] for r in data["monthly"]), fact_daily + fact_8h)
check("data.json station annual day sum",
      sum(r[4] for r in data["station_annual"]), fact_daily + fact_8h)
check("data.json stations", len(data["stations"]), 524)
check("data.json meta fact total", data["meta"]["counts"]["fact_total"], 5215840)

# Spot check a dashboard number against a direct warehouse query.
pm10_2025 = con.execute("""
    SELECT ROUND(AVG(f.value), 1) FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10' AND dd.year = 2025""").fetchone()[0]
rows = [r for r in data["monthly"] if r[0] == 2025 and r[4] == 0]
dash_pm10_2025 = round(sum(r[5] * r[6] for r in rows) / sum(r[6] for r in rows), 1)
check("PM10 2025 mean, dashboard against warehouse", dash_pm10_2025, pm10_2025)

no2_breaches = con.execute("""
    SELECT COUNT(*) FROM (
        SELECT 1 FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = 'NO2'
        GROUP BY dd.year, f.station_key HAVING AVG(f.value) > 40)""").fetchone()[0]
check("NO2 breach station years", no2_breaches, 204)

expected_csv = {
    "dim_station": 2404, "dim_component": 12, "dim_date": 3652,
    "fact_station_annual": 15250, "fact_land_monthly": 24824,
    "fact_daily_national": 21197,
}
for name, want in expected_csv.items():
    with open(f"powerbi/data/{name}.csv") as fh:
        got = sum(1 for _ in csv.reader(fh)) - 1
    check(f"powerbi/data/{name}.csv rows", got, want)

wb = load_workbook("outputs/Air_Quality_KPI_Workbook.xlsx", read_only=True)
check("excel sheets", len(wb.sheetnames), 8)
ws = wb["NO2 annual limit breaches"]
check("excel NO2 breach rows", ws.max_row - 4, 204)

with open("notebooks/air_quality_key_numbers.ipynb") as fh:
    nb = json.load(fh)
check("notebook cells", len(nb["cells"]), 12)

with open("sql/queries.sql") as fh:
    queries = fh.read()
check("queries.sql analytics files included",
      queries.count("sql/analytics/"), 22 + 1)  # 22 headers plus the map note

for page in ("dashboard/index.html", "dashboard/model.html",
             "dashboard/pipeline.html"):
    with open(page) as fh:
        html = fh.read()
    check(f"{page} has no em dash", "—" in html, False)

if failures:
    print(f"\n{len(failures)} check(s) failed: {failures}")
    sys.exit(1)
print("\nAll Stage 5 checks passed.")
