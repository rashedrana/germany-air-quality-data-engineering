"""Stage 5 build: dashboard aggregates, Power BI CSVs, Excel KPI workbook,
notebook and the combined queries.sql, all from the Gold warehouse.

Run from the project root:
    .venv/bin/python scripts/build_stage5.py

Every total is checked against the warehouse before anything is written.
The full Gold fact tables stay in warehouse/air_quality.duckdb (gitignored,
172 MB). The Power BI package ships the dimensions plus analysis grain
aggregates as CSV, which is the grain the dashboard visuals use.
"""
import json
import os
import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

COMPONENTS = [
    # code in dim_component, display label, unit, scope, daily threshold, threshold label
    ("PM10", "PM10", "ug/m3", "daily mean", 50.0, "EU daily limit 50"),
    ("PM2", "PM2.5", "ug/m3", "daily mean", 25.0, "WHO daily guideline 25"),
    ("NO2", "NO2", "ug/m3", "daily mean derived from hourly", 40.0, "days above the 40 annual limit value"),
    ("O3", "O3", "ug/m3", "maximum 8 hour mean", 120.0, "EU 8 hour target 120"),
    ("SO2", "SO2", "ug/m3", "daily mean", 125.0, "EU daily limit 125"),
    ("CO", "CO", "mg/m3", "maximum 8 hour mean", 10.0, "EU 8 hour limit 10"),
]
DAILY_CODES = {"PM10", "PM2", "NO2", "SO2"}

con = duckdb.connect("warehouse/air_quality.duckdb", read_only=True)

# One unified fact view: daily scope plus the 8 hour maximum scope.
con.execute("""
CREATE OR REPLACE TEMP VIEW fact_all AS
SELECT date_key, station_key, component_key, value, 'daily' AS scope
FROM gold.fact_measurements
UNION ALL
SELECT date_key, station_key, component_key, value, '8h' AS scope
FROM gold.fact_measurements_8h
""")

counts = {
    "fact_daily": con.execute("SELECT COUNT(*) FROM gold.fact_measurements").fetchone()[0],
    "fact_8h": con.execute("SELECT COUNT(*) FROM gold.fact_measurements_8h").fetchone()[0],
    "dim_station": con.execute("SELECT COUNT(*) FROM gold.dim_station").fetchone()[0],
    "dim_date": con.execute("SELECT COUNT(*) FROM gold.dim_date").fetchone()[0],
    "stations_daily": con.execute(
        "SELECT COUNT(DISTINCT station_key) FROM gold.fact_measurements").fetchone()[0],
    "stations_8h": con.execute(
        "SELECT COUNT(DISTINCT station_key) FROM gold.fact_measurements_8h").fetchone()[0],
    "stations_any": con.execute(
        "SELECT COUNT(DISTINCT station_key) FROM fact_all").fetchone()[0],
    "date_min": str(con.execute("SELECT MIN(date_key) FROM fact_all").fetchone()[0]),
    "date_max": str(con.execute("SELECT MAX(date_key) FROM fact_all").fetchone()[0]),
}
counts["fact_total"] = counts["fact_daily"] + counts["fact_8h"]
assert counts["fact_total"] == 5215840, counts
assert counts["stations_daily"] == 512, counts

lands = [r[0] for r in con.execute(
    "SELECT DISTINCT land FROM gold.dim_station ORDER BY land").fetchall()]
types = ["traffic", "background", "industry"]
settings = ["urban", "suburban", "rural"]
comp_idx = {c[0]: i for i, c in enumerate(COMPONENTS)}
threshold_case = "CASE dc.component_code " + " ".join(
    f"WHEN '{c[0]}' THEN {c[4]}" for c in COMPONENTS) + " END"

def rows(sql):
    return con.execute(sql).fetchall()

# Monthly grain: year, month, land, station type, component.
monthly = []
for y, m, land, typ, code, mean, n, exc, st in rows(f"""
    SELECT dd.year, dd.month, ds.land, ds.station_type, dc.component_code,
           ROUND(AVG(f.value), 3), COUNT(*),
           SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END),
           COUNT(DISTINCT f.station_key)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2, 3, 4, 5 ORDER BY 1, 2, 3, 4, 5"""):
    monthly.append([y, m, lands.index(land), types.index(typ), comp_idx[code],
                    mean, n, int(exc), st])
assert sum(r[6] for r in monthly) == counts["fact_total"], "monthly sum mismatch"

# Monthly by station setting (ozone rural against urban question).
monthly_setting = []
for y, m, setting, code, mean, n, exc in rows(f"""
    SELECT dd.year, dd.month, ds.station_setting, dc.component_code,
           ROUND(AVG(f.value), 3), COUNT(*),
           SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE ds.station_setting IN ('urban', 'suburban', 'rural')
    GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4"""):
    monthly_setting.append([y, m, settings.index(setting), comp_idx[code],
                            mean, n, int(exc)])

# Reporting stations only, for the map and the station panels.
station_rows = rows("""
    SELECT ds.station_key, ds.station_code, ds.station_name, ds.station_city,
           ds.land, ds.station_type, ds.station_setting, ds.latitude, ds.longitude
    FROM gold.dim_station ds
    WHERE ds.station_key IN (SELECT DISTINCT station_key FROM fact_all)
    ORDER BY ds.station_key""")
stations = []
station_pos = {}
for i, (key, code, name, city, land, typ, setting, lat, lon) in enumerate(station_rows):
    station_pos[key] = i
    stations.append({"code": code, "name": name, "city": city, "land": land,
                     "type": typ, "setting": setting, "lat": lat, "lon": lon})
assert len(stations) == counts["stations_any"]

# Station annual grain.
station_annual = []
for key, y, code, mean, days, exc, mx in rows(f"""
    SELECT f.station_key, dd.year, dc.component_code,
           ROUND(AVG(f.value), 3), COUNT(*),
           SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END),
           ROUND(MAX(f.value), 2)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"""):
    station_annual.append([station_pos[key], y, comp_idx[code], mean, days,
                           int(exc), mx])
assert sum(r[4] for r in station_annual) == counts["fact_total"]

# National daily grain for the worst days panel.
daily_national = []
for dk, code, mean, st, exc_st in rows(f"""
    SELECT f.date_key, dc.component_code, ROUND(AVG(f.value), 3),
           COUNT(DISTINCT f.station_key),
           SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END)
    FROM fact_all f
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2 ORDER BY 1, 2"""):
    daily_national.append([dk, comp_idx[code], mean, st, int(exc_st)])

# Percentiles per Land, year and component.
percentiles = []
for y, land, code, p50, p90, p99, n in rows("""
    SELECT dd.year, ds.land, dc.component_code,
           ROUND(quantile_cont(f.value, 0.5), 2),
           ROUND(quantile_cont(f.value, 0.9), 2),
           ROUND(quantile_cont(f.value, 0.99), 2),
           COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"""):
    percentiles.append([y, lands.index(land), comp_idx[code], p50, p90, p99, n])

# Weekday against weekend.
weekend = []
for y, code, typ, is_we, mean, n in rows("""
    SELECT dd.year, dc.component_code, ds.station_type, dd.is_weekend,
           ROUND(AVG(f.value), 3), COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4"""):
    weekend.append([y, comp_idx[code], types.index(typ), 1 if is_we else 0, mean, n])

# Coverage: stations reporting per component and year.
coverage = []
for y, code, st, n in rows("""
    SELECT dd.year, dc.component_code, COUNT(DISTINCT f.station_key), COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2 ORDER BY 1, 2"""):
    coverage.append([y, comp_idx[code], st, n])

# Completeness per Land, component and year: reported station days over
# reporting stations times days present in the date dimension that year.
completeness = []
for y, land, code, reported, st, days_in_year in rows("""
    WITH scope AS (
        SELECT year, COUNT(DISTINCT date) AS days_in_year
        FROM gold.dim_date GROUP BY year
    )
    SELECT dd.year, ds.land, dc.component_code, COUNT(*),
           COUNT(DISTINCT f.station_key), scope.days_in_year
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    JOIN scope ON scope.year = dd.year
    GROUP BY 1, 2, 3, 6 ORDER BY 1, 2, 3"""):
    pct = round(100.0 * reported / (st * days_in_year), 1) if st else None
    completeness.append([y, lands.index(land), comp_idx[code], reported, st, pct])

data = {
    "meta": {
        "title": "Germany Air Quality, 2016 to 2025",
        "source": "Umweltbundesamt (UBA) Luftdaten API v4",
        "source_url": "https://luftdaten.umweltbundesamt.de",
        "counts": counts,
        "years": list(range(2016, 2026)),
        "lands": lands,
        "types": types,
        "settings": settings,
        "components": [
            {"code": c[0], "label": c[1], "unit": c[2], "scope": c[3],
             "threshold": c[4], "threshold_label": c[5]}
            for c in COMPONENTS
        ],
        "columns": {
            "monthly": ["year", "month", "land", "type", "component", "mean", "n", "exceed", "stations"],
            "monthly_setting": ["year", "month", "setting", "component", "mean", "n", "exceed"],
            "station_annual": ["station", "year", "component", "mean", "days", "exceed", "max"],
            "daily_national": ["date_key", "component", "mean", "stations", "exceed_stations"],
            "percentiles": ["year", "land", "component", "p50", "p90", "p99", "n"],
            "weekend": ["year", "component", "type", "is_weekend", "mean", "n"],
            "coverage": ["year", "component", "stations", "n"],
            "completeness": ["year", "land", "component", "reported", "stations", "pct"],
        },
    },
    "stations": stations,
    "monthly": monthly,
    "monthly_setting": monthly_setting,
    "station_annual": station_annual,
    "daily_national": daily_national,
    "percentiles": percentiles,
    "weekend": weekend,
    "coverage": coverage,
    "completeness": completeness,
}

os.makedirs("dashboard", exist_ok=True)
with open("dashboard/data.json", "w") as fh:
    json.dump(data, fh, separators=(",", ":"), ensure_ascii=False)
print("dashboard/data.json", os.path.getsize("dashboard/data.json"), "bytes")
print("monthly rows", len(monthly), "station annual rows", len(station_annual),
      "stations", len(stations))

# Power BI CSVs: dimensions in full, facts at dashboard grain.
os.makedirs("powerbi/data", exist_ok=True)
exports = {
    "dim_station": "SELECT * FROM gold.dim_station ORDER BY station_key",
    "dim_component": "SELECT * FROM gold.dim_component ORDER BY component_key",
    "dim_date": "SELECT date_key, CAST(date AS DATE) AS date, year, month, month_name, "
                "day_of_month, quarter, weekday_name, is_weekend, season "
                "FROM gold.dim_date ORDER BY date_key",
    "fact_station_annual": f"""
        SELECT f.station_key, dd.year, dc.component_code,
               ROUND(AVG(f.value), 3) AS annual_mean, COUNT(*) AS reported_days,
               SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END) AS exceedance_days,
               ROUND(MAX(f.value), 2) AS max_daily_value
        FROM fact_all f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_component dc USING (component_key)
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""",
    "fact_land_monthly": f"""
        SELECT dd.year, dd.month, ds.land, ds.station_type, dc.component_code,
               ROUND(AVG(f.value), 3) AS monthly_mean, COUNT(*) AS measurements,
               SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END) AS exceedance_days,
               COUNT(DISTINCT f.station_key) AS stations_reporting
        FROM fact_all f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_station ds USING (station_key)
        JOIN gold.dim_component dc USING (component_key)
        GROUP BY 1, 2, 3, 4, 5 ORDER BY 1, 2, 3, 4, 5""",
    "fact_daily_national": f"""
        SELECT f.date_key, dc.component_code, ROUND(AVG(f.value), 3) AS national_mean,
               COUNT(DISTINCT f.station_key) AS stations_reporting,
               SUM(CASE WHEN f.value > {threshold_case} THEN 1 ELSE 0 END) AS stations_above_threshold
        FROM fact_all f
        JOIN gold.dim_component dc USING (component_key)
        GROUP BY 1, 2 ORDER BY 1, 2""",
}
export_counts = {}
for name, sql in exports.items():
    path = f"powerbi/data/{name}.csv"
    con.execute(f"COPY ({sql}) TO '{path}' (HEADER, DELIMITER ',')")
    export_counts[name] = con.execute(f"SELECT COUNT(*) FROM ({sql})").fetchone()[0]
    print(path, export_counts[name], "rows")

# Headline numbers for the docs, recomputed here so prose never drifts.
def one(sql):
    return con.execute(sql).fetchone()

numbers = {"counts": counts, "exports": export_counts}
numbers["annual_mean"] = {
    f"{code}_{y}": one(f"""
        SELECT ROUND(AVG(f.value), 2) FROM fact_all f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = '{code}' AND dd.year = {y}""")[0]
    for code in ("PM10", "NO2", "PM2", "O3") for y in (2016, 2025)
}
numbers["no2_breaches_by_year"] = rows("""
    SELECT year, COUNT(*) FROM (
        SELECT dd.year, f.station_key, AVG(f.value) AS m
        FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = 'NO2'
        GROUP BY 1, 2 HAVING AVG(f.value) > 40
    ) GROUP BY year ORDER BY year""")
numbers["no2_breaches_total"] = sum(r[1] for r in numbers["no2_breaches_by_year"])
numbers["pm10_breach_station_years"] = rows("""
    SELECT ds.station_name, dd.year, SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS days
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10'
    GROUP BY 1, 2 HAVING SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) > 35
    ORDER BY 2""")
numbers["worst_no2"] = one("""
    SELECT ds.station_name, dd.year, ROUND(AVG(f.value), 1), COUNT(*)
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'NO2'
    GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 1""")
numbers["top_pm10_2025_min300"] = rows("""
    SELECT ds.station_name, ds.land, ROUND(AVG(f.value), 1), COUNT(*),
           SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END)
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10' AND dd.year = 2025
    GROUP BY 1, 2 HAVING COUNT(*) >= 300 ORDER BY 3 DESC LIMIT 10""")
numbers["land_pm10_2025"] = rows("""
    SELECT ds.land, ROUND(AVG(f.value), 1), COUNT(DISTINCT f.station_key), COUNT(*)
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10' AND dd.year = 2025
    GROUP BY 1 ORDER BY 2 DESC""")
numbers["lockdown"] = rows("""
    SELECT dc.component_code, ds.station_type, dd.year, ROUND(AVG(f.value), 1)
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code IN ('NO2', 'PM10') AND dd.month IN (3, 4, 5)
      AND dd.year IN (2019, 2020, 2021)
    GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")
numbers["ozone_summer_2018"] = rows("""
    SELECT ds.station_setting, ROUND(AVG(f.value), 1), ROUND(MAX(f.value), 0),
           COUNT(DISTINCT f.station_key)
    FROM gold.fact_measurements_8h f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'O3' AND dd.year = 2018 AND dd.month IN (6, 7, 8)
    GROUP BY 1 ORDER BY 2 DESC""")
numbers["worst_day_pm10"] = one("""
    SELECT f.date_key, ROUND(AVG(f.value), 1),
           SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END), COUNT(*)
    FROM gold.fact_measurements f
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10'
    GROUP BY 1 ORDER BY 2 DESC LIMIT 1""")
numbers["coverage_pm2"] = rows("""
    SELECT dd.year, COUNT(DISTINCT f.station_key) FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM2' GROUP BY 1 ORDER BY 1""")
numbers["improvers_pm10"] = rows("""
    WITH annual AS (
        SELECT f.station_key, ds.station_name, dd.year, AVG(f.value) AS m, COUNT(*) AS days
        FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_station ds USING (station_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = 'PM10' AND dd.year IN (2016, 2025)
        GROUP BY 1, 2, 3
    )
    SELECT a.station_name, ROUND(a.m, 1), ROUND(b.m, 1), ROUND(b.m - a.m, 1)
    FROM annual a JOIN annual b USING (station_key)
    WHERE a.year = 2016 AND b.year = 2025 AND a.days >= 300 AND b.days >= 300
    ORDER BY 4 ASC LIMIT 5""")
with open("docs/stage5_numbers.json", "w") as fh:
    json.dump(numbers, fh, indent=1, ensure_ascii=False, default=str)
print(json.dumps(numbers, indent=1, ensure_ascii=False, default=str)[:4000])
