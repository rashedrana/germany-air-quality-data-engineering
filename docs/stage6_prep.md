# Stage 6 preparation record, 22 December 2026

Status: VERIFIED READY for the 23 December 2026 publish slot
(air-quality-stage6-publish-dec23), pre-approved by the user on
20 December 2026 conditional on this preparation verifying. Nothing
was pushed or published in this preparation run.

## Stage 5 state confirmed

Stage 5 complete (commit d5bf986, docs/stage5_run.md), plus the
21 December CI fix (commit 78f5f32). Working tree was clean at the
start of this run.

## Verification run today

- scripts/verify_stage5.py: all checks pass.
- pytest tests/ -q with the built warehouse: 10 passed.
- Fresh clone simulation of GitHub Actions CI: compileall clean,
  pytest 1 passed and 9 skipped (warehouse tests skip without data,
  synthetic transform smoke test passes). CI should go green on the
  first push; that is the first real CI run and stays a publish day
  check.
- Em dash scan over all tracked files: none in public text. The only
  match is the checker string inside scripts/verify_stage5.py.
- Tracked tree: 115 files, about 5.7 MB. No parquet, warehouse or
  raw JSON data files are tracked.

## Prepared in this run

- README.md: recruiter headline section with verified numbers and
  the live dashboard and repository links, honest Docker and CI
  wording kept (Docker Compose validated, not run; CI from first
  push).
- CV_BULLETS.md: full and one line CV bullets with verified numbers.
- dashboard/index.html, model.html, pipeline.html: GitHub repository
  link added next to the UBA link, so the published pages link back
  to the repo.

## Publish checklist for 23 December

1. Create the public GitHub repository
   rashedrana/germany-air-quality-data-engineering and push master.
   Only the user's Allow tap may be needed.
2. Confirm GitHub Actions CI green on the pushed repo. If red, fix
   and push again the same day; do not announce before green.
3. Publish the dashboard inside rashedrana.github.io as an internal
   page at dashboards/germany-air-quality/ (index.html, model.html,
   pipeline.html, data.json from dashboard/ in this repo).
4. Add the detailed portfolio card linking the live dashboard, this
   repository and, later, the scientific paper. Card text below.
5. Verify the live page and card links after publish, then report.

## Portfolio card text (ready to paste)

Title: Germany Air Quality: Data Engineering Pipeline and Dashboard

Body: End to end pipeline on the official Umweltbundesamt air quality
API. 38.7 million Bronze rows become 5,215,840 Gold fact rows from
512 stations, 2016 to 2025, in a medallion warehouse with SQL
transforms, a 22 query analytics bank, dbt, Airflow and PySpark.
NO2 annual mean fell from 25.0 to 15.2 ug/m3 and EU limit breaches
fell from 65 station-years in 2016 to 0 in 2024 and 2025. The
20 question dashboard runs on the Gold star schema, with a Power BI
package beside it.

Links: Live dashboard
https://rashedrana.github.io/dashboards/germany-air-quality/ and
GitHub https://github.com/rashedrana/germany-air-quality-data-engineering
(scientific paper link to be added later).

## Holiday note

24, 25 and 26 December 2026 are a full holiday at the user's
direction, no commits at all. The publish must land on 23 December
or wait until 27 December.
