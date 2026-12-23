# Stage 5 run record, 17 December 2026

Stage 5 ran on Thursday 17 December 2026, pulled forward from the
19 to 21 December window at the user's decision on 15 December, with
Wednesday 16 December off, so Sunday 20 December stays light for the
Europe Tourism publish. Repo stays local. Nothing was pushed to
GitHub and the dashboard was not published. Stage 6 waits for the
user's explicit go ahead.

## Verified warehouse numbers, rechecked before quoting

- Gold fact rows 5,215,840: fact_measurements 3,966,298 daily means
  plus fact_measurements_8h 1,249,542 maximum 8 hour means.
- 512 stations report daily values, 374 report 8 hour values, 524
  report in either scope. dim_station holds 2,404 stations, 1,177
  active. dim_date 3,652 days, 2 January 2016 to 31 December 2025.
- Components in the facts: PM10 1,330,783 rows, NO2 1,421,397,
  PM2.5 837,103, SO2 377,015, O3 949,145, CO 300,397.
- Headline answers hold: NO2 annual mean 25.0 ug/m3 in 2016 to 15.2
  in 2025, 204 NO2 breach station years falling to 0 in 2024 and
  2025, PM10 17.9 to 14.7, exactly 2 station years pass the 35 day
  PM10 rule, lockdown spring traffic NO2 down 17 percent against
  traffic PM10 down 6 percent.

## What was built

- Web dashboard, `dashboard/index.html` plus `dashboard/data.json`
  (about 2.0 MB of aggregates): 20 questions and 20 visual types in
  the portfolio series standard. Slicers for year, Land, station
  type and component. Six KPI cards. A statistics line under every
  panel, computed for the current slicer choice. A visible data
  source panel with definitions and caveats. Q2 always shows NO2,
  Q3 always PM10 exceedance, Q9 always spring NO2 and PM10, Q11
  always ozone, and the scope note says so.
- Data Model page, `dashboard/model.html`: star schema diagram with
  verified row counts, table dictionary, cleaning rules, definitions
  and the data source panel.
- Pipeline page, `dashboard/pipeline.html`: medallion flow with
  layer counts, the recorded Airflow DAG run with task durations,
  dbt lineage, verification record and SQL at every layer. Docker
  wording stays at validated only.
- Power BI package, `powerbi/`: README, model diagram with
  relationships, DAX measures with a question map and 2025 check
  figures, four page layout spec, and CSVs in `powerbi/data/`
  (dim_station 2,404 rows, dim_component 12, dim_date 3,652,
  fact_station_annual 15,250, fact_land_monthly 24,824,
  fact_daily_national 21,197). The full daily facts stay in the
  DuckDB warehouse. The aggregates are the grain the visuals use.
  Three panels need a note in Power BI: Q10 weekend split, Q11
  setting grain and Q13 percentiles need an extra aggregate table or
  a warehouse connection. The layout spec says exactly that instead
  of pretending the CSVs cover them.
- Series artefacts: `QUESTIONS.md` with 20 questions and verified
  answers, `sql/queries.sql` with the 22 query bank in one file and
  the question map, `notebooks/air_quality_key_numbers.ipynb` with
  12 cells and computed outputs, `outputs/Air_Quality_KPI_Workbook.xlsx`
  with 8 sheets, `DATA_DICTIONARY.md`, `PIPELINE.md`.
- Build and verify scripts: `scripts/build_stage5.py`,
  `scripts/build_stage5_outputs.py`, `scripts/verify_stage5.py`.
  openpyxl added to requirements.txt for the workbook build.
- README and PLAN updated with the Stage 5 result. The CV bullet now
  says 20 questions.

## Verification

- `scripts/build_stage5.py` asserts the Gold totals and the
  aggregate sums before writing. Monthly aggregates sum to
  5,215,840 measurements, station annual days sum to the same.
- `scripts/verify_stage5.py` recounts independently: warehouse
  totals, data.json sums, PM10 2025 mean 14.7 on both sides, 204
  NO2 breach station years, all six CSV row counts, Excel sheet
  count and breach rows, notebook cells, queries.sql coverage, no
  em dash in the three dashboard pages. All checks pass.
- Dashboard JavaScript exercised headlessly across slicer
  combinations: 6 components, 3 years, 4 Land choices, 3 station
  types. Every panel renders, no NaN and no undefined text. Default
  view checked against the headline numbers: PM10 2025 mean 14.7,
  390 stations, worst station Essen Gladbecker Straße 25.2 over
  351 days, traffic background correlation r = 0.97 with a 4.5
  ug/m3 premium.
- Public text scanned for em dashes and unnecessary hyphens. Only
  mandatory forms remain: file names, CLI flags, SQL comments,
  standard compounds and station names as published.
- pytest still passes. See the commit for the exact state.

## What remains

Stage 6 only, on the user's explicit go ahead: final recruiter
README pass, repo push to GitHub with CI green, dashboard publish
inside rashedrana.github.io with a detailed card linking repo,
dashboard and later the scientific paper. The conditional Saturday
19 December continuation slot is not needed, Stage 5 finished inside
the Thursday window. Sunday 20 December stays light for the Europe
Tourism publish.
