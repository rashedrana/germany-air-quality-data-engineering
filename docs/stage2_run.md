# Stage 2 run record (2026-12-05)

Everything below was produced by actually running the code in this repo
on 2026-12-05. Commands:

```bash
python -m src.backfill                 # 720 daily chunks + 120 CO 8h-max chunks
python -m src.ingest_no2_hourly        # 120 hourly chunks (NO2 daily derivation)
python -m src.build_warehouse          # Bronze -> Silver -> Gold, counts to docs/stage2_counts.json
python -m pytest tests/ -q             # 9 passed
cd dbt_project && dbt run && dbt test  # 3 models, 7 tests, all pass
```

## The headline numbers

| Layer | Rows |
|---|---|
| Bronze, daily + 8h chunks (960 chunks) | 3,914,052 |
| Bronze, NO2 hourly chunks (120 chunks) | 34,784,636 |
| Silver measurements (daily + 8h scopes) | 3,794,443 |
| Silver NO2 daily means derived from hourly | 1,421,397 |
| Gold fact_measurements (daily) | 3,966,298 |
| Gold fact_measurements_8h (8h maximum) | 1,249,542 |
| Gold fact rows, both fact tables | 5,215,840 |
| Gold dim_station / dim_component / dim_date | 2,404 / 12 / 3,652 |
| dbt mart_station_annual / mart_land_monthly | 11,600 / 7,871 |

Coverage: 2016-01-02 to 2025-12-31 (3,652 calendar days in dim_date;
the API delivers no 1 January daily rows, see data_source.md).
512 distinct stations report in Silver; per component the station count
is far below the 2,404 historic stations in the dimension, which is the
main reason the Gold total (5,215,840) lands below the 8 to 10 million
planning estimate in PLAN.md: that estimate assumed roughly 450 active
stations for every component, but SO2 reports from about 110 to 380
stations, CO from about 80 to 90, and three components have no daily
mean scope at all (next section). The numbers above are the real ones.

### Bronze rows per component, scope and year (nulls = API rows with no value)

| Component | Scope | Year | Rows | Null values | Stations |
|---|---|---|---|---|---|
| PM10 | 1 | 2016 | 135,044 | 2,034 | 382 |
| PM10 | 1 | 2017 | 136,071 | 2,731 | 386 |
| PM10 | 1 | 2018 | 135,905 | 2,838 | 385 |
| PM10 | 1 | 2019 | 136,467 | 2,483 | 389 |
| PM10 | 1 | 2020 | 134,254 | 2,554 | 385 |
| PM10 | 1 | 2021 | 135,761 | 3,110 | 388 |
| PM10 | 1 | 2022 | 135,424 | 2,656 | 389 |
| PM10 | 1 | 2023 | 136,845 | 2,659 | 388 |
| PM10 | 1 | 2024 | 135,831 | 2,551 | 389 |
| PM10 | 1 | 2025 | 135,970 | 3,173 | 390 |
| CO | 5 | 2016 | 34,338 | 367 | 97 |
| CO | 5 | 2017 | 32,829 | 586 | 93 |
| CO | 5 | 2018 | 32,123 | 1,898 | 91 |
| CO | 5 | 2019 | 32,113 | 1,167 | 91 |
| CO | 5 | 2020 | 31,555 | 1,134 | 91 |
| CO | 5 | 2021 | 31,088 | 894 | 91 |
| CO | 5 | 2022 | 31,157 | 836 | 89 |
| CO | 5 | 2023 | 31,280 | 3,557 | 89 |
| CO | 5 | 2024 | 27,966 | 411 | 79 |
| CO | 5 | 2025 | 27,534 | 736 | 78 |
| O3 | 5 | 2016 | 95,226 | 1,513 | 269 |
| O3 | 5 | 2017 | 94,957 | 3,251 | 269 |
| O3 | 5 | 2018 | 93,898 | 2,275 | 266 |
| O3 | 5 | 2019 | 94,957 | 1,688 | 269 |
| O3 | 5 | 2020 | 97,003 | 2,979 | 275 |
| O3 | 5 | 2021 | 97,586 | 1,828 | 279 |
| O3 | 5 | 2022 | 97,718 | 2,304 | 282 |
| O3 | 5 | 2023 | 100,133 | 2,255 | 284 |
| O3 | 5 | 2024 | 100,088 | 2,365 | 284 |
| O3 | 5 | 2025 | 100,928 | 2,891 | 286 |
| SO2 | 1 | 2016 | 48,498 | 663 | 137 |
| SO2 | 1 | 2017 | 45,537 | 1,230 | 129 |
| SO2 | 1 | 2018 | 44,125 | 3,902 | 125 |
| SO2 | 1 | 2019 | 41,057 | 3,109 | 117 |
| SO2 | 1 | 2020 | 40,271 | 2,302 | 115 |
| SO2 | 1 | 2021 | 38,950 | 1,767 | 113 |
| SO2 | 1 | 2022 | 38,634 | 1,665 | 113 |
| SO2 | 1 | 2023 | 37,520 | 4,081 | 111 |
| SO2 | 1 | 2024 | 34,339 | 2,356 | 98 |
| SO2 | 1 | 2025 | 31,786 | 2,627 | 94 |
| PM2.5 | 1 | 2016 | 50,976 | 1,814 | 144 |
| PM2.5 | 1 | 2017 | 55,774 | 2,237 | 158 |
| PM2.5 | 1 | 2018 | 59,657 | 2,321 | 169 |
| PM2.5 | 1 | 2019 | 76,954 | 2,425 | 218 |
| PM2.5 | 1 | 2020 | 80,004 | 2,472 | 226 |
| PM2.5 | 1 | 2021 | 95,663 | 5,842 | 271 |
| PM2.5 | 1 | 2022 | 100,986 | 3,551 | 287 |
| PM2.5 | 1 | 2023 | 109,664 | 5,666 | 311 |
| PM2.5 | 1 | 2024 | 118,682 | 4,520 | 339 |
| PM2.5 | 1 | 2025 | 122,926 | 3,335 | 355 |

### Bronze NO2 hourly rows per year (scope 2, derivation input)

| Component | Scope | Year | Rows | Null values | Stations |
|---|---|---|---|---|---|
| NO2 | 2 | 2016 | 3,437,232 | 84,903 | 404 |
| NO2 | 2 | 2017 | 3,495,408 | 117,723 | 412 |
| NO2 | 2 | 2018 | 3,469,956 | 89,522 | 409 |
| NO2 | 2 | 2019 | 3,495,812 | 91,269 | 413 |
| NO2 | 2 | 2020 | 3,466,592 | 108,235 | 416 |
| NO2 | 2 | 2021 | 3,492,466 | 98,362 | 416 |
| NO2 | 2 | 2022 | 3,484,839 | 110,874 | 415 |
| NO2 | 2 | 2023 | 3,493,205 | 86,519 | 413 |
| NO2 | 2 | 2024 | 3,487,375 | 98,442 | 415 |
| NO2 | 2 | 2025 | 3,461,751 | 107,567 | 411 |

### Silver rows per component, scope and year

| Component | Scope | Year | Rows |
|---|---|---|---|
| PM10 | 1 | 2016 | 133,010 |
| PM10 | 1 | 2017 | 133,340 |
| PM10 | 1 | 2018 | 133,067 |
| PM10 | 1 | 2019 | 133,984 |
| PM10 | 1 | 2020 | 131,700 |
| PM10 | 1 | 2021 | 132,651 |
| PM10 | 1 | 2022 | 132,768 |
| PM10 | 1 | 2023 | 134,186 |
| PM10 | 1 | 2024 | 133,280 |
| PM10 | 1 | 2025 | 132,797 |
| CO | 5 | 2016 | 33,971 |
| CO | 5 | 2017 | 32,243 |
| CO | 5 | 2018 | 30,225 |
| CO | 5 | 2019 | 30,946 |
| CO | 5 | 2020 | 30,421 |
| CO | 5 | 2021 | 30,194 |
| CO | 5 | 2022 | 30,321 |
| CO | 5 | 2023 | 27,723 |
| CO | 5 | 2024 | 27,555 |
| CO | 5 | 2025 | 26,798 |
| O3 | 5 | 2016 | 93,713 |
| O3 | 5 | 2017 | 91,706 |
| O3 | 5 | 2018 | 91,623 |
| O3 | 5 | 2019 | 93,269 |
| O3 | 5 | 2020 | 94,024 |
| O3 | 5 | 2021 | 95,758 |
| O3 | 5 | 2022 | 95,414 |
| O3 | 5 | 2023 | 97,878 |
| O3 | 5 | 2024 | 97,723 |
| O3 | 5 | 2025 | 98,037 |
| SO2 | 1 | 2016 | 47,835 |
| SO2 | 1 | 2017 | 44,307 |
| SO2 | 1 | 2018 | 40,223 |
| SO2 | 1 | 2019 | 37,948 |
| SO2 | 1 | 2020 | 37,969 |
| SO2 | 1 | 2021 | 37,183 |
| SO2 | 1 | 2022 | 36,969 |
| SO2 | 1 | 2023 | 33,439 |
| SO2 | 1 | 2024 | 31,983 |
| SO2 | 1 | 2025 | 29,159 |
| PM2.5 | 1 | 2016 | 49,162 |
| PM2.5 | 1 | 2017 | 53,537 |
| PM2.5 | 1 | 2018 | 57,336 |
| PM2.5 | 1 | 2019 | 74,529 |
| PM2.5 | 1 | 2020 | 77,532 |
| PM2.5 | 1 | 2021 | 89,821 |
| PM2.5 | 1 | 2022 | 97,435 |
| PM2.5 | 1 | 2023 | 103,998 |
| PM2.5 | 1 | 2024 | 114,162 |
| PM2.5 | 1 | 2025 | 119,591 |

### Gold fact_measurements rows per component and year (daily; NO2 derived from hourly)

| Component | Year | Rows |
|---|---|---|
| PM10 | 2016 | 133,010 |
| PM10 | 2017 | 133,340 |
| PM10 | 2018 | 133,067 |
| PM10 | 2019 | 133,984 |
| PM10 | 2020 | 131,700 |
| PM10 | 2021 | 132,651 |
| PM10 | 2022 | 132,768 |
| PM10 | 2023 | 134,186 |
| PM10 | 2024 | 133,280 |
| PM10 | 2025 | 132,797 |
| SO2 | 2016 | 47,835 |
| SO2 | 2017 | 44,307 |
| SO2 | 2018 | 40,223 |
| SO2 | 2019 | 37,948 |
| SO2 | 2020 | 37,969 |
| SO2 | 2021 | 37,183 |
| SO2 | 2022 | 36,969 |
| SO2 | 2023 | 33,439 |
| SO2 | 2024 | 31,983 |
| SO2 | 2025 | 29,159 |
| NO2 | 2016 | 141,146 |
| NO2 | 2017 | 142,000 |
| NO2 | 2018 | 142,149 |
| NO2 | 2019 | 143,122 |
| NO2 | 2020 | 141,166 |
| NO2 | 2021 | 142,733 |
| NO2 | 2022 | 141,751 |
| NO2 | 2023 | 143,290 |
| NO2 | 2024 | 142,617 |
| NO2 | 2025 | 141,423 |
| PM2.5 | 2016 | 49,162 |
| PM2.5 | 2017 | 53,537 |
| PM2.5 | 2018 | 57,336 |
| PM2.5 | 2019 | 74,529 |
| PM2.5 | 2020 | 77,532 |
| PM2.5 | 2021 | 89,821 |
| PM2.5 | 2022 | 97,435 |
| PM2.5 | 2023 | 103,998 |
| PM2.5 | 2024 | 114,162 |
| PM2.5 | 2025 | 119,591 |

### Gold fact_measurements_8h rows per component and year (scope 5)

| Component | Year | Rows |
|---|---|---|
| CO | 2016 | 33,971 |
| CO | 2017 | 32,243 |
| CO | 2018 | 30,225 |
| CO | 2019 | 30,946 |
| CO | 2020 | 30,421 |
| CO | 2021 | 30,194 |
| CO | 2022 | 30,321 |
| CO | 2023 | 27,723 |
| CO | 2024 | 27,555 |
| CO | 2025 | 26,798 |
| O3 | 2016 | 93,713 |
| O3 | 2017 | 91,706 |
| O3 | 2018 | 91,623 |
| O3 | 2019 | 93,269 |
| O3 | 2020 | 94,024 |
| O3 | 2021 | 95,758 |
| O3 | 2022 | 95,414 |
| O3 | 2023 | 97,878 |
| O3 | 2024 | 97,723 |
| O3 | 2025 | 98,037 |

## API quirks found in Stage 2

1. **No daily-mean scope for NO2, O3 or CO.** Probing all six scopes for
   all six core components (7-day window, June 2023) showed: PM10, PM2.5
   and SO2 publish a daily average (scope 1); NO2 publishes only hourly
   (scope 2) and the daily maximum of hourly values (scope 3); O3 and CO
   publish their daily product as the maximum 8 hour mean (scope 5, the
   EU regulatory metric for both). All 360 monthly scope-1 chunks for
   NO2, O3 and CO returned HTTP 200 with an empty data object; they are
   recorded in the manifest as done with 0 rows, not as failures.
2. **Consequence for the pipeline:** O3 and CO load at scope 5 into
   gold.fact_measurements_8h. NO2 daily means are derived from the
   hourly scope in sql/transforms/04b_no2_daily_from_hourly.sql
   (34,784,636 hourly Bronze rows to 1,421,397 daily rows; a day needs
   at least 18 hourly values, the 75 percent EU capture threshold).
3. **Empty chunks need a typed parquet.** The first warehouse build
   failed on the columnless parquet of a 0-row chunk; the backfill now
   writes a typed empty parquet for genuinely empty chunks and the
   transforms read with union_by_name.
4. **Resumability was exercised for real:** the NO2 hourly run was
   killed after 71 of 120 chunks (the supervising shell was terminated);
   the restart skipped all 71 finished chunks from the manifest and
   completed the remaining 49. No chunk was pulled twice.
5. **No failed chunks.** 1,080 chunks in total (960 in the main
   manifest, 120 NO2 hourly), every one done; the retry path was never
   needed beyond single attempts.

## Verification on the full warehouse

- All 22 SQL analytics queries return rows (Stage 1: 19 of 22).
  Q06 (NO2 annual limit breaches): 204 station-years, worst Stuttgart
  Am Neckartor 2016 at 81.9 ug/m3. Q07 (ozone summer peaks, 8h scope):
  30 rows. Q13 (PM10, more than 35 exceedance days): exactly 2
  station-years, Stuttgart Am Neckartor 2016 (60 days) and 2017 (43).
- pytest: 9 passed. dbt run: 3 models built. dbt test: 7 passed.
- Fact reconciliation: Gold daily fact = Silver scope-1 rows plus
  derived NO2 daily rows, asserted by tests/test_warehouse.py.
- Warehouse file: 91 MB DuckDB; Gold fact parquet 13 MB, 8h fact 3.2 MB.
