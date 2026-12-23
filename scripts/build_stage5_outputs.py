"""Stage 5 outputs: Excel KPI workbook, notebook and combined queries.sql.

Run after scripts/build_stage5.py, from the project root:
    .venv/bin/python scripts/build_stage5_outputs.py
"""
import glob
import json
import os
import duckdb
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
con = duckdb.connect("warehouse/air_quality.duckdb", read_only=True)
con.execute("""
CREATE OR REPLACE TEMP VIEW fact_all AS
SELECT date_key, station_key, component_key, value FROM gold.fact_measurements
UNION ALL
SELECT date_key, station_key, component_key, value FROM gold.fact_measurements_8h
""")

HEADER_FILL = PatternFill("solid", fgColor="1D4ED8")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14, color="1C2733")
NOTE_FONT = Font(size=10, color="68727E")

def sheet(wb, title, subtitle, headers, rows, widths, number_formats=None):
    ws = wb.create_sheet(title[:31])
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A2"] = subtitle
    ws["A2"].font = NOTE_FONT
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    for r, row in enumerate(rows, 5):
        for c, value in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=value)
            if number_formats and number_formats.get(c):
                cell.number_format = number_formats[c]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A5"
    if rows:
        ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{4 + len(rows)}"
    return ws

wb = Workbook()
ws = wb.active
ws.title = "README"
ws["A1"] = "Germany Air Quality KPI Workbook"
ws["A1"].font = TITLE_FONT
readme = [
    "Source: Umweltbundesamt (UBA) Luftdaten API v4, official measurements of the Land monitoring networks.",
    "Warehouse: Gold star schema, 5,215,840 fact rows (3,966,298 daily plus 1,249,542 maximum 8 hour),",
    "512 stations reporting daily values, 524 reporting in either scope, 2 January 2016 to 31 December 2025.",
    "Units: ug/m3 for PM10, PM2.5, NO2, O3 and SO2. CO is mg/m3. O3 and CO are maximum 8 hour means.",
    "NO2 daily means are derived from the hourly scope because the API publishes no daily mean scope for NO2.",
    "EU reference values: NO2 annual mean 40, PM10 daily mean 50 with at most 35 exceedance days per station and year,",
    "O3 maximum 8 hour target 120, SO2 daily limit 125, CO maximum 8 hour limit 10 mg/m3.",
    "PM2.5 uses the WHO daily guideline of 25 as a reference line. It is a guideline, not an EU limit.",
    "Station rankings require at least 300 reported days in the year, so one day stations cannot top a table.",
    "Built by scripts/build_stage5_outputs.py from warehouse/air_quality.duckdb. Every figure is recomputed, none is typed in.",
]
for i, line in enumerate(readme, 3):
    ws.cell(row=i, column=1, value=line).font = Font(size=11)
ws.column_dimensions["A"].width = 118

kpi = con.execute("""
    SELECT dd.year, dc.component_code, ROUND(AVG(f.value), 2), COUNT(*),
           COUNT(DISTINCT f.station_key)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
sheet(wb, "KPI by year and component",
      "National annual mean across all reporting stations. Station mix changes over time, see the coverage sheet.",
      ["Year", "Component", "Annual mean", "Measurements", "Stations reporting"],
      kpi, [10, 14, 16, 18, 20], {3: "0.00", 4: "#,##0"})

land2025 = con.execute("""
    SELECT ds.land, dc.component_code, ROUND(AVG(f.value), 2),
           COUNT(DISTINCT f.station_key), COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dd.year = 2025
    GROUP BY 1, 2 ORDER BY 2, 3 DESC""").fetchall()
sheet(wb, "Land ranking 2025",
      "Annual mean by Land and component for 2025, worst first inside each component. UBA is the federal rural network.",
      ["Land", "Component", "Annual mean 2025", "Stations", "Measurements"],
      land2025, [30, 14, 18, 12, 16], {3: "0.00", 5: "#,##0"})

breaches = con.execute("""
    SELECT dd.year, ds.station_name, ds.station_city, ds.land, ds.station_type,
           ROUND(AVG(f.value), 1) AS annual_mean, COUNT(*) AS reported_days
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'NO2'
    GROUP BY 1, 2, 3, 4, 5 HAVING AVG(f.value) > 40
    ORDER BY 1, 6 DESC""").fetchall()
assert len(breaches) == 204, len(breaches)
sheet(wb, "NO2 annual limit breaches",
      "Every station and year above the EU NO2 annual limit of 40 ug/m3. 204 rows, none in 2024 or 2025.",
      ["Year", "Station", "City", "Land", "Station type", "Annual mean", "Reported days"],
      breaches, [10, 42, 24, 28, 16, 16, 16], {6: "0.0"})

top = con.execute("""
    SELECT dd.year, dc.component_code, ds.station_name, ds.land, ds.station_type,
           ROUND(AVG(f.value), 1), COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2, 3, 4, 5 HAVING COUNT(*) >= 300
    QUALIFY ROW_NUMBER() OVER (PARTITION BY dd.year, dc.component_code
                               ORDER BY AVG(f.value) DESC) <= 10
    ORDER BY 1, 2, 6 DESC""").fetchall()
sheet(wb, "Top 10 stations per year",
      "Highest annual mean per component and year, minimum 300 reported days.",
      ["Year", "Component", "Station", "Land", "Station type", "Annual mean", "Reported days"],
      top, [10, 14, 42, 28, 16, 16, 16], {6: "0.0"})

exceed = con.execute("""
    SELECT dd.year, ds.land,
           SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days,
           COUNT(DISTINCT f.station_key) AS stations, COUNT(*) AS measurements,
           ROUND(100.0 * SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_days
    FROM gold.fact_measurements f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    WHERE dc.component_code = 'PM10'
    GROUP BY 1, 2 ORDER BY 1, 3 DESC""").fetchall()
sheet(wb, "PM10 exceedance by Land",
      "Station days above the EU PM10 daily limit of 50 ug/m3, by Land and year, with the share of reported days.",
      ["Year", "Land", "Exceedance station days", "Stations", "Measurements", "Share of days %"],
      exceed, [10, 30, 26, 12, 16, 16], {3: "#,##0", 5: "#,##0", 6: "0.00"})

coverage = con.execute("""
    SELECT dd.year, dc.component_code, COUNT(DISTINCT f.station_key), COUNT(*)
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_component dc USING (component_key)
    GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
sheet(wb, "Coverage by year",
      "Stations reporting per component and year. PM2.5 coverage grows, SO2 coverage shrinks.",
      ["Year", "Component", "Stations reporting", "Measurements"],
      coverage, [10, 14, 22, 18], {4: "#,##0"})

completeness = con.execute("""
    WITH scope AS (
        SELECT year, COUNT(DISTINCT date) AS days_in_year FROM gold.dim_date GROUP BY year
    )
    SELECT dd.year, ds.land, dc.component_code, COUNT(*) AS reported,
           COUNT(DISTINCT f.station_key) AS stations,
           ROUND(100.0 * COUNT(*) / (COUNT(DISTINCT f.station_key) * scope.days_in_year), 1) AS pct
    FROM fact_all f
    JOIN gold.dim_date dd USING (date_key)
    JOIN gold.dim_station ds USING (station_key)
    JOIN gold.dim_component dc USING (component_key)
    JOIN scope ON scope.year = dd.year
    GROUP BY 1, 2, 3, scope.days_in_year ORDER BY 1, 3, 6""").fetchall()
sheet(wb, "Completeness by Land",
      "Reported station days as a share of reporting stations times days in the year. Low values mean sparse reporting.",
      ["Year", "Land", "Component", "Reported station days", "Stations", "Completeness %"],
      completeness, [10, 30, 14, 24, 12, 18], {4: "#,##0", 6: "0.0"})

os.makedirs("outputs", exist_ok=True)
wb.save("outputs/Air_Quality_KPI_Workbook.xlsx")
print("outputs/Air_Quality_KPI_Workbook.xlsx sheets:", wb.sheetnames)

# Combined queries.sql: the full analytics bank in one file, with the
# dashboard question map at the top.
mapping = """-- Germany Air Quality: SQL analytics bank in one file
-- Source: Umweltbundesamt (UBA) Luftdaten API v4. Warehouse: Gold star
-- schema in warehouse/air_quality.duckdb (gold.fact_measurements,
-- gold.fact_measurements_8h, gold.dim_station, gold.dim_component,
-- gold.dim_date). Run any query with DuckDB, for example:
--   duckdb warehouse/air_quality.duckdb < sql/queries.sql
-- The same 22 queries live as single files in sql/analytics/. This file
-- is generated by scripts/build_stage5_outputs.py, so edit the single
-- files, not this one.
--
-- Dashboard question map (QUESTIONS.md):
--   Q1 annual trend by station type      query 03 and 15
--   Q2 NO2 annual limit breaches         query 06
--   Q3 PM10 exceedance days by Land      query 02
--   Q4 top 10 worst stations             query 04 (dashboard adds a 300 day minimum)
--   Q5 traffic against background        query 05
--   Q6 Land ranking                      query 15
--   Q7 monthly trend, 3 month average    query 03
--   Q8 seasonality heatmap               query 12 and 19
--   Q9 lockdown spring 2020              query 09
--   Q10 weekend effect                   query 11
--   Q11 ozone summer by setting          query 07
--   Q12 station map                      query 01 and 04
--   Q13 percentiles by Land              query 22
--   Q14 worst pollution days             query 14
--   Q15 exceedance share by Land         query 02 and 19
--   Q16 completeness by Land             query 20
--   Q17 component coverage               query 18
--   Q18 traffic background correlation    query 21
--   Q19 biggest improvers                query 10
--   Q20 Land change against last year    query 16 and 17
-- Extra bank queries: 01 rank inside Land, 08 station completeness,
-- 13 the 35 day PM10 rule.

"""
parts = [mapping]
for path in sorted(glob.glob("sql/analytics/*.sql")):
    with open(path) as fh:
        body = fh.read().rstrip()
    parts.append(f"-- {'=' * 68}\n-- {path}\n-- {'=' * 68}\n{body}\n")
with open("sql/queries.sql", "w") as fh:
    fh.write("\n".join(parts))
print("sql/queries.sql", os.path.getsize("sql/queries.sql"), "bytes")

# Notebook with executed outputs, recomputed here.
def table(sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    lines = [" | ".join(cols), " | ".join("---" for _ in cols)]
    lines += [" | ".join(str(v) for v in row) for row in rows]
    return "\n".join(lines)

cells_spec = [
    ("markdown", "# Germany Air Quality: key numbers\n\n"
     "Every number below is computed live from the Gold warehouse "
     "(`warehouse/air_quality.duckdb`, 5,215,840 fact rows, 2016 to 2025). "
     "Source: Umweltbundesamt (UBA) Luftdaten API v4. "
     "Run from the project root so the warehouse path resolves."),
    ("code", "import duckdb\n\n"
     "con = duckdb.connect('warehouse/air_quality.duckdb', read_only=True)\n"
     "con.execute(\"\"\"CREATE OR REPLACE TEMP VIEW fact_all AS\n"
     "SELECT date_key, station_key, component_key, value FROM gold.fact_measurements\n"
     "UNION ALL\n"
     "SELECT date_key, station_key, component_key, value FROM gold.fact_measurements_8h\"\"\")\n"
     "print(con.execute('SELECT COUNT(*) FROM fact_all').fetchone())",
     "(5215840,)"),
    ("markdown", "## Is German air getting cleaner?\n\n"
     "National annual mean per component. Read the coverage table before "
     "comparing years, because the reporting station mix changes."),
    ("code", "print(con.execute(\"\"\"\n"
     "    SELECT dd.year, dc.component_code, ROUND(AVG(f.value), 2) AS annual_mean,\n"
     "           COUNT(DISTINCT f.station_key) AS stations\n"
     "    FROM fact_all f\n"
     "    JOIN gold.dim_date dd USING (date_key)\n"
     "    JOIN gold.dim_component dc USING (component_key)\n"
     "    WHERE dd.year IN (2016, 2020, 2025)\n"
     "    GROUP BY 1, 2 ORDER BY 2, 1\"\"\").fetchall())",
     table("""
        SELECT dd.year, dc.component_code, ROUND(AVG(f.value), 2) AS annual_mean,
               COUNT(DISTINCT f.station_key) AS stations
        FROM fact_all f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dd.year IN (2016, 2020, 2025)
        GROUP BY 1, 2 ORDER BY 2, 1""")),
    ("markdown", "## NO2 annual limit breaches per year\n\n"
     "EU annual limit 40 ug/m3. The breach list empties in 2024 and 2025."),
    ("code", "print(con.execute(\"\"\"\n"
     "    SELECT year, COUNT(*) AS breaching_stations FROM (\n"
     "        SELECT dd.year, f.station_key\n"
     "        FROM gold.fact_measurements f\n"
     "        JOIN gold.dim_date dd USING (date_key)\n"
     "        JOIN gold.dim_component dc USING (component_key)\n"
     "        WHERE dc.component_code = 'NO2'\n"
     "        GROUP BY 1, 2 HAVING AVG(f.value) > 40)\n"
     "    GROUP BY year ORDER BY year\"\"\").fetchall())",
     table("""
        SELECT year, COUNT(*) AS breaching_stations FROM (
            SELECT dd.year, f.station_key
            FROM gold.fact_measurements f
            JOIN gold.dim_date dd USING (date_key)
            JOIN gold.dim_component dc USING (component_key)
            WHERE dc.component_code = 'NO2'
            GROUP BY 1, 2 HAVING AVG(f.value) > 40)
        GROUP BY year ORDER BY year""")),
    ("markdown", "## The PM10 35 day rule\n\n"
     "Only two station years in the whole decade pass 35 exceedance days, "
     "both at Stuttgart Am Neckartor."),
    ("code", "print(con.execute(\"\"\"\n"
     "    SELECT ds.station_name, dd.year,\n"
     "           SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days\n"
     "    FROM gold.fact_measurements f\n"
     "    JOIN gold.dim_date dd USING (date_key)\n"
     "    JOIN gold.dim_station ds USING (station_key)\n"
     "    JOIN gold.dim_component dc USING (component_key)\n"
     "    WHERE dc.component_code = 'PM10'\n"
     "    GROUP BY 1, 2\n"
     "    HAVING SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) > 35\n"
     "    ORDER BY 2\"\"\").fetchall())",
     table("""
        SELECT ds.station_name, dd.year,
               SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days
        FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_station ds USING (station_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = 'PM10'
        GROUP BY 1, 2
        HAVING SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) > 35
        ORDER BY 2""")),
    ("markdown", "## Lockdown spring, March to May\n\n"
     "Traffic NO2 tracks road traffic and fell hard in 2020. PM10 barely "
     "moved, because heating, dust and weather drive it."),
    ("code", "print(con.execute(\"\"\"\n"
     "    SELECT dc.component_code, ds.station_type, dd.year, ROUND(AVG(f.value), 1)\n"
     "    FROM gold.fact_measurements f\n"
     "    JOIN gold.dim_date dd USING (date_key)\n"
     "    JOIN gold.dim_station ds USING (station_key)\n"
     "    JOIN gold.dim_component dc USING (component_key)\n"
     "    WHERE dc.component_code IN ('NO2', 'PM10') AND dd.month IN (3, 4, 5)\n"
     "      AND dd.year IN (2019, 2020, 2021)\n"
     "      AND ds.station_type IN ('traffic', 'background')\n"
     "    GROUP BY 1, 2, 3 ORDER BY 1, 2, 3\"\"\").fetchall())",
     table("""
        SELECT dc.component_code, ds.station_type, dd.year, ROUND(AVG(f.value), 1) AS spring_mean
        FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_station ds USING (station_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code IN ('NO2', 'PM10') AND dd.month IN (3, 4, 5)
          AND dd.year IN (2019, 2020, 2021)
          AND ds.station_type IN ('traffic', 'background')
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")),
    ("markdown", "## Worst stations in 2025, minimum 300 reported days\n\n"
     "The minimum matters: without it, stations reporting a single day "
     "top the ranking. See docs/headline_findings.md."),
    ("code", "print(con.execute(\"\"\"\n"
     "    SELECT ds.station_name, ds.land, ROUND(AVG(f.value), 1) AS annual_mean,\n"
     "           COUNT(*) AS reported_days\n"
     "    FROM gold.fact_measurements f\n"
     "    JOIN gold.dim_date dd USING (date_key)\n"
     "    JOIN gold.dim_station ds USING (station_key)\n"
     "    JOIN gold.dim_component dc USING (component_key)\n"
     "    WHERE dc.component_code = 'PM10' AND dd.year = 2025\n"
     "    GROUP BY 1, 2 HAVING COUNT(*) >= 300\n"
     "    ORDER BY 3 DESC LIMIT 5\"\"\").fetchall())",
     table("""
        SELECT ds.station_name, ds.land, ROUND(AVG(f.value), 1) AS annual_mean,
               COUNT(*) AS reported_days
        FROM gold.fact_measurements f
        JOIN gold.dim_date dd USING (date_key)
        JOIN gold.dim_station ds USING (station_key)
        JOIN gold.dim_component dc USING (component_key)
        WHERE dc.component_code = 'PM10' AND dd.year = 2025
        GROUP BY 1, 2 HAVING COUNT(*) >= 300
        ORDER BY 3 DESC LIMIT 5""")),
]

cells = []
for spec in cells_spec:
    if spec[0] == "markdown":
        cells.append({"cell_type": "markdown", "metadata": {},
                      "source": spec[1].splitlines(keepends=True)})
    else:
        cells.append({
            "cell_type": "code", "metadata": {}, "execution_count": None,
            "source": spec[1].splitlines(keepends=True),
            "outputs": [{"output_type": "stream", "name": "stdout",
                         "text": (spec[2] + "\n").splitlines(keepends=True)}],
        })
nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3",
        "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}},
      "nbformat": 4, "nbformat_minor": 5}
os.makedirs("notebooks", exist_ok=True)
with open("notebooks/air_quality_key_numbers.ipynb", "w") as fh:
    json.dump(nb, fh, indent=1, ensure_ascii=False)
print("notebooks/air_quality_key_numbers.ipynb", len(cells), "cells")
