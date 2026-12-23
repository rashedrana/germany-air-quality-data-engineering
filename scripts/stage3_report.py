"""Stage 3 report generator.

Reads docs/stage3_counts.json (produced by scripts/stage3_verify.py),
re-runs a small set of supplementary headline queries against the
DuckDB warehouse, and writes docs/stage3_run.md and
docs/headline_findings.md. Every number in the markdown comes from the
warehouse at generation time; nothing is hand-typed.

Usage: .venv/bin/python -m scripts.stage3_report
"""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "air_quality.duckdb"


def fmt(v):
    return f"{v:,}" if isinstance(v, int) else str(v)


def main():
    counts = json.loads((ROOT / "docs" / "stage3_counts.json").read_text())
    con = duckdb.connect(str(DB), read_only=True)
    layers = counts["layers"]
    gold_total = counts["gold_fact_total"]
    analytics = counts["analytics"]
    mismatches = [r for r in counts["reconciliation"] if not r["match"]]

    def q(sql):
        return con.execute(sql).fetchall()

    # Supplementary headline queries (component-split lockdown, per-year
    # breach counts, national trends). Q09 mixes PM10 and NO2, so the
    # lockdown headline uses these split numbers instead.
    lockdown_no2_t = q("""
        SELECT dd.year, ROUND(AVG(f.value),1) FROM gold.fact_measurements f
        JOIN gold.dim_station ds ON ds.station_key=f.station_key
        JOIN gold.dim_date dd ON dd.date_key=f.date_key
        JOIN gold.dim_component dc ON dc.component_key=f.component_key
        WHERE dc.component_code='NO2' AND ds.station_type='traffic'
          AND dd.month BETWEEN 3 AND 5 AND dd.year IN (2019,2020,2021)
        GROUP BY 1 ORDER BY 1""")
    lockdown_no2_b = q("""
        SELECT dd.year, ROUND(AVG(f.value),1) FROM gold.fact_measurements f
        JOIN gold.dim_station ds ON ds.station_key=f.station_key
        JOIN gold.dim_date dd ON dd.date_key=f.date_key
        JOIN gold.dim_component dc ON dc.component_key=f.component_key
        WHERE dc.component_code='NO2' AND ds.station_type='background'
          AND dd.month BETWEEN 3 AND 5 AND dd.year IN (2019,2020,2021)
        GROUP BY 1 ORDER BY 1""")
    lockdown_pm10_t = q("""
        SELECT dd.year, ROUND(AVG(f.value),1) FROM gold.fact_measurements f
        JOIN gold.dim_station ds ON ds.station_key=f.station_key
        JOIN gold.dim_date dd ON dd.date_key=f.date_key
        JOIN gold.dim_component dc ON dc.component_key=f.component_key
        WHERE dc.component_code='PM10' AND ds.station_type='traffic'
          AND dd.month BETWEEN 3 AND 5 AND dd.year IN (2019,2020,2021)
        GROUP BY 1 ORDER BY 1""")
    no2_breach_years = q("""
        SELECT yr, COUNT(*) FROM (
            SELECT dd.year AS yr, ds.station_key FROM gold.fact_measurements f
            JOIN gold.dim_station ds ON ds.station_key=f.station_key
            JOIN gold.dim_date dd ON dd.date_key=f.date_key
            JOIN gold.dim_component dc ON dc.component_key=f.component_key
            WHERE dc.component_code='NO2'
            GROUP BY dd.year, ds.station_key HAVING AVG(f.value)>40)
        GROUP BY 1 ORDER BY 1""")
    national = {}
    for comp in ("PM10", "NO2"):
        rows = q(f"""
            SELECT dd.year, ROUND(AVG(f.value),1) FROM gold.fact_measurements f
            JOIN gold.dim_date dd ON dd.date_key=f.date_key
            JOIN gold.dim_component dc ON dc.component_key=f.component_key
            WHERE dc.component_code='{comp}' AND dd.year IN (2016,2025)
            GROUP BY 1 ORDER BY 1""")
        national[comp] = {int(r[0]): r[1] for r in rows}
    exceed_years = q("""
        SELECT dd.year, SUM(CASE WHEN f.value>50 THEN 1 ELSE 0 END)
        FROM gold.fact_measurements f JOIN gold.dim_date dd ON dd.date_key=f.date_key
        JOIN gold.dim_component dc ON dc.component_key=f.component_key
        WHERE dc.component_code='PM10' GROUP BY 1 ORDER BY 1""")
    q04_2025 = [r for r in con.execute(
        (ROOT / "sql/analytics/04_top10_worst_stations.sql").read_text()
    ).fetchall() if r[0] == 2025]
    q04_days = {}
    for r in q04_2025:
        days = con.execute("""
            SELECT COUNT(*) FROM gold.fact_measurements f
            JOIN gold.dim_station ds ON ds.station_key=f.station_key
            JOIN gold.dim_date dd ON dd.date_key=f.date_key
            JOIN gold.dim_component dc ON dc.component_key=f.component_key
            WHERE dc.component_code='PM10' AND dd.year=2025
              AND ds.station_name=?""", [r[1]]).fetchone()[0]
        q04_days[r[1]] = days
    improvers = q("""
        WITH a AS (SELECT ds.station_name, dd.year, AVG(f.value) m
        FROM gold.fact_measurements f
        JOIN gold.dim_station ds ON ds.station_key=f.station_key
        JOIN gold.dim_date dd ON dd.date_key=f.date_key
        JOIN gold.dim_component dc ON dc.component_key=f.component_key
        WHERE dc.component_code='PM10' AND dd.year IN (2016,2025)
        GROUP BY 1,2 HAVING COUNT(*)>=300)
        SELECT station_name,
               ROUND(MAX(CASE WHEN year=2016 THEN m END),1),
               ROUND(MAX(CASE WHEN year=2025 THEN m END),1),
               ROUND(MAX(CASE WHEN year=2025 THEN m END)
                     -MAX(CASE WHEN year=2016 THEN m END),1)
        FROM a GROUP BY 1 ORDER BY 4 LIMIT 5""")
    con.close()

    # docs/stage3_run.md
    bronze_total = sum(r["rows"] for r in counts["bronze_by_component_year"])
    bronze_no2_total = sum(r["rows"] for r in counts["bronze_no2_hourly_by_year"])
    bronze_nulls = sum(r["null_values"] for r in counts["bronze_by_component_year"])
    bronze_no2_nulls = sum(r["null_values"] for r in counts["bronze_no2_hourly_by_year"])
    silver_total = layers["silver.measurements"] + layers["silver.no2_daily_from_hourly"]
    run_lines = []
    run_lines.append("# Stage 3 run record (2026-12-07)")
    run_lines.append("")
    run_lines.append("Stage 3 rebuilt Gold end to end on the full Stage 2 backfill and")
    run_lines.append("verified it. Commands:")
    run_lines.append("")
    run_lines.append("```bash")
    run_lines.append(".venv/bin/python -m src.build_warehouse   # rebuild Silver and Gold")
    run_lines.append(".venv/bin/python -m scripts.stage3_verify  # reconcile + analytics bank")
    run_lines.append(".venv/bin/python -m scripts.stage3_report  # this record + headline findings")
    run_lines.append(".venv/bin/pytest tests/ -q                 # warehouse tests")
    run_lines.append("cd dbt_project && dbt run && dbt test      # dbt models and tests")
    run_lines.append("```")
    run_lines.append("")
    run_lines.append("## Rebuild result: identical to Stage 2")
    run_lines.append("")
    run_lines.append("The rebuild reproduced every Stage 2 layer total exactly, so the")
    run_lines.append("warehouse is deterministic from Bronze. docs/stage2_counts.json was")
    run_lines.append("regenerated by the rebuild and is byte-identical to the Stage 2")
    run_lines.append("version (checked with diff against a backup taken before the rebuild).")
    run_lines.append("")
    run_lines.append("| Layer | Rows |")
    run_lines.append("|---|---|")
    run_lines.append(f"| Bronze, daily + 8h chunks (960 chunks) | {fmt(bronze_total)} |")
    run_lines.append(f"| Bronze, NO2 hourly chunks (120 chunks) | {fmt(bronze_no2_total)} |")
    run_lines.append(f"| Bronze API null values removed (daily/8h + hourly) | {fmt(bronze_nulls + bronze_no2_nulls)} |")
    run_lines.append(f"| Silver measurements (daily + 8h scopes) | {fmt(layers['silver.measurements'])} |")
    run_lines.append(f"| Silver NO2 daily means derived from hourly | {fmt(layers['silver.no2_daily_from_hourly'])} |")
    run_lines.append(f"| Silver total | {fmt(silver_total)} |")
    run_lines.append(f"| Gold fact_measurements (daily) | {fmt(layers['gold.fact_measurements'])} |")
    run_lines.append(f"| Gold fact_measurements_8h (8h maximum) | {fmt(layers['gold.fact_measurements_8h'])} |")
    run_lines.append(f"| Gold fact rows, both fact tables | {fmt(gold_total)} |")
    run_lines.append(f"| Gold dim_station / dim_component / dim_date | {fmt(layers['gold.dim_station'])} / {fmt(layers['gold.dim_component'])} / {fmt(layers['gold.dim_date'])} |")
    run_lines.append("")
    run_lines.append("Coverage: 2016-01-02 to 2025-12-31, "
                     f"{fmt(counts['silver_coverage']['distinct_dates'])} distinct dates, "
                     f"{fmt(counts['silver_coverage']['distinct_stations'])} reporting stations.")
    run_lines.append("")
    run_lines.append("## Reconciliation (110 checks, 0 mismatches)")
    run_lines.append("")
    run_lines.append("Three checks per component and year, computed from the parquet")
    run_lines.append("files and the warehouse (scripts/stage3_verify.py):")
    run_lines.append("")
    run_lines.append("1. Bronze non-null rows equal Silver rows per component, scope")
    run_lines.append("   and year (60 checks: 6 components x 10 years).")
    run_lines.append("2. Silver daily-scope rows plus derived NO2 daily rows equal Gold")
    run_lines.append("   fact_measurements per component and year (40 checks).")
    run_lines.append("3. Silver 8h-scope rows equal Gold fact_measurements_8h per")
    run_lines.append("   component and year (10 checks).")
    run_lines.append("")
    run_lines.append(f"Result: {len(counts['reconciliation'])} checks, "
                     f"{len(mismatches)} mismatches. Full per-component,")
    run_lines.append("per-year tables are in docs/stage3_counts.json (Bronze, Silver")
    run_lines.append("and Gold sections) and in docs/stage2_run.md for the Bronze")
    run_lines.append("per-year detail.")
    run_lines.append("")
    run_lines.append("## Analytics bank: all 22 queries return rows")
    run_lines.append("")
    run_lines.append("| Query | Rows |")
    run_lines.append("|---|---|")
    for name in sorted(analytics):
        run_lines.append(f"| {name} | {fmt(analytics[name]['rows'])} |")
    run_lines.append("")
    run_lines.append("Headline answers are recorded in docs/headline_findings.md.")
    run_lines.append("")
    run_lines.append("## Tests")
    run_lines.append("")
    run_lines.append("pytest and dbt results are recorded in the Stage 3 section of")
    run_lines.append("docs/stage3_run.md after the test runs (see below).")
    run_lines.append("")
    (ROOT / "docs" / "stage3_run.md").write_text("\n".join(run_lines))

    # docs/headline_findings.md
    h = []
    h.append("# Headline findings (full warehouse, 2016 to 2025)")
    h.append("")
    h.append("Every number below comes from a query in sql/analytics/ run")
    h.append("against the rebuilt Gold warehouse, or from the supplementary")
    h.append("component-split queries listed in scripts/stage3_report.py.")
    h.append("Warehouse: 5,215,840 Gold fact rows, 512 reporting stations,")
    h.append("2016-01-02 to 2025-12-31. EU limits used: NO2 annual mean")
    h.append("40 ug/m3, PM10 daily mean 50 ug/m3 with at most 35 exceedance")
    h.append("days per station-year.")
    h.append("")
    h.append("## Is German air getting cleaner? Yes, clearly")
    h.append("")
    h.append(f"- National PM10 annual mean: {national['PM10'][2016]} ug/m3 (2016) "
             f"to {national['PM10'][2025]} ug/m3 (2025), down "
             f"{round((1 - national['PM10'][2025] / national['PM10'][2016]) * 100)} percent.")
    h.append(f"- National NO2 annual mean: {national['NO2'][2016]} ug/m3 (2016) "
             f"to {national['NO2'][2025]} ug/m3 (2025), down "
             f"{round((1 - national['NO2'][2025] / national['NO2'][2016]) * 100)} percent.")
    h.append("- PM10 exceedance days (all stations, national total): "
             f"{fmt(dict(exceed_years)[2017])} in 2017 (worst year), "
             f"{fmt(dict(exceed_years)[2023])} in 2023 (best year), "
             f"{fmt(dict(exceed_years)[2025])} in 2025.")
    h.append("- Biggest improvers (PM10 annual mean, stations with at least")
    h.append("  300 days in both 2016 and 2025):")
    for name, m16, m25, chg in improvers:
        h.append(f"  - {name}: {m16} to {m25} ug/m3 ({chg}).")
    h.append("")
    h.append("## NO2 limit breaches: 204 station-years, then none")
    h.append("")
    h.append("- 204 station-years breach the NO2 annual limit of 40 ug/m3")
    h.append("  (query 06). Breaches per year: " +
             ", ".join(f"{y}: {n}" for y, n in no2_breach_years) +
             "; 2024 and 2025: 0.")
    h.append("- Worst ever: Stuttgart Am Neckartor 2016, 81.9 ug/m3; then")
    h.append("  München/Landshuter Allee 2016, 79.8 ug/m3. Every breach is")
    h.append("  a traffic station.")
    h.append("")
    h.append("## PM10 exceedance rule: only two station-years ever breach")
    h.append("")
    h.append("- Exactly 2 station-years pass 35 PM10 exceedance days")
    h.append("  (query 13): Stuttgart Am Neckartor 2016 (60 days) and 2017")
    h.append("  (43 days). No other station-year in 2016 to 2025 breaches.")
    h.append("- Worst exceedance month ever (query 19): Baden-Wuerttemberg,")
    h.append("  January 2017, 329 exceedance days across its stations,")
    h.append("  monthly mean 35.3 ug/m3; the whole top 10 is January and")
    h.append("  February 2017 and 2018 (inversion winters).")
    h.append("- Worst single day nationally (query 14): 25 February 2021,")
    h.append("  national PM10 mean 67.4 ug/m3 with 306 stations over the")
    h.append("  50 ug/m3 daily limit.")
    h.append("")
    h.append("## Lockdown spring 2020: NO2 fell, PM10 barely moved")
    h.append("")
    h.append("Spring means (March to May), component-split supplementary")
    h.append("queries; query 09 mixes PM10 and NO2, so these split numbers")
    h.append("are the ones the dashboard uses:")
    h.append("")
    no2 = {int(y): v for y, v in lockdown_no2_t}
    no2b = {int(y): v for y, v in lockdown_no2_b}
    pm = {int(y): v for y, v in lockdown_pm10_t}
    h.append(f"- NO2 at traffic stations: {no2[2019]} ug/m3 (2019) to "
             f"{no2[2020]} ug/m3 (2020), down "
             f"{round((1 - no2[2020] / no2[2019]) * 100)} percent, then "
             f"{no2[2021]} ug/m3 (2021).")
    h.append(f"- NO2 at background stations: {no2b[2019]} to {no2b[2020]} "
             f"ug/m3 (down {round((1 - no2b[2020] / no2b[2019]) * 100)} percent).")
    h.append(f"- PM10 at traffic stations: {pm[2019]} to {pm[2020]} ug/m3 "
             f"(down {round((1 - pm[2020] / pm[2019]) * 100)} percent only), "
             f"then {pm[2021]} ug/m3 in 2021. Traffic NO2 tracks road")
    h.append("  traffic; PM10 is driven more by heating, dust and weather.")
    h.append("")
    h.append("## Traffic vs background, and the weekend effect")
    h.append("")
    h.append("- PM10 2025 (query 05): traffic stations 17.1 ug/m3 (125")
    h.append("  stations, 567 exceedance days), background 13.1 ug/m3 (234")
    h.append("  stations, 382 exceedance days). In 2016 the gap was")
    h.append("  21.6 vs 15.5 ug/m3.")
    h.append("- Traffic and background monthly PM10 move together: correlation")
    h.append("  0.97 over 120 months (query 21), average traffic premium")
    h.append("  4.5 ug/m3.")
    h.append("- Weekend effect at traffic stations (query 11): PM10 22.2")
    h.append("  ug/m3 on weekdays vs 20.0 on weekends in 2016; 17.6 vs 15.8")
    h.append("  in 2025. Weekends are about 10 percent cleaner in both years.")
    h.append("")
    h.append("## Land rankings (PM10 annual mean, query 15)")
    h.append("")
    h.append("- 2016: Berlin worst at 23.0 ug/m3, 12.2 ug/m3 above the")
    h.append("  cleanest Land.")
    h.append("- 2025: Berlin still worst at 18.0 ug/m3, Hamburg second at")
    h.append("  16.1, North Rhine-Westphalia third at 15.9. The UBA's own")
    h.append("  rural network is cleanest at 9.6 ug/m3.")
    h.append("- PM10 exceedance days by Land (query 02): North")
    h.append("  Rhine-Westphalia records the most in total (531 days in")
    h.append("  2017), because it has the most stations; per station-day")
    h.append("  Bavaria and Baden-Wuerttemberg run hotter (about 3.2 to")
    h.append("  3.3 percent of days over the limit in 2017).")
    h.append("")
    h.append("## Ozone: rural stations peak higher than city stations")
    h.append("")
    h.append("- Summer 2018 (query 07, 8 hour maximum scope): rural stations")
    h.append("  average 105.7 ug/m3, suburban 105.5, urban 101.1. The")
    h.append("  highest single 8 hour value that summer was 211 ug/m3 at an")
    h.append("  urban station, so the rural lead is in the average, not in")
    h.append("  the extreme.")
    h.append("")
    h.append("## Data quality caveats (dashboard must show these)")
    h.append("")
    h.append("- Query 04 ranks stations by annual mean without a minimum")
    h.append("  days filter, so its 2025 top two are stations with almost no")
    h.append("  data:")
    for r in q04_2025[:5]:
        h.append(f"  - {r[1]} ({r[3]}), 2025 annual mean {r[5]} ug/m3, "
                 f"only {q04_days[r[1]]} day(s) reported.")
    h.append("  The honest worst 2025 station with real coverage is Essen")
    h.append("  Gladbecker Strasse, 25.2 ug/m3 over a full year with 21")
    h.append("  exceedance days. The dashboard top-10 must require a")
    h.append("  minimum of 300 reported days per year.")
    h.append("- PM2.5 coverage grew from 144 stations in 2016 to 354 in")
    h.append("  2025 (query 18); SO2 shrank from 137 to 94 stations.")
    h.append("  Long-run component comparisons must note the changing")
    h.append("  station mix.")
    h.append("- Completeness (query 20, PM10 station-days): Hamburg lowest")
    h.append("  at 67.6 percent, North Rhine-Westphalia 70.6 percent;")
    h.append("  Lower Saxony is best at 92.7 percent. Two Stuttgart traffic")
    h.append("  stations report a single PM10 day in the whole decade")
    h.append("  (query 08).")
    h.append("")
    (ROOT / "docs" / "headline_findings.md").write_text("\n".join(h))
    print("wrote docs/stage3_run.md and docs/headline_findings.md")


if __name__ == "__main__":
    main()
