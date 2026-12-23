# Data Model: Germany Air Quality (Power BI)

Load the six CSVs from `data/` with Get Data, Text/CSV. Table names
below assume the file names without the extension. Row counts are
verified against the Gold warehouse by `scripts/build_stage5.py`.

## Tables

| Table | Rows | Grain |
|---|---|---|
| dim_station | 2,404 | One row per station, historic included, 1,177 active |
| dim_component | 12 | One row per API component, six loaded into the facts |
| dim_date | 3,652 | One row per day, 2 January 2016 to 31 December 2025 |
| fact_station_annual | 15,250 | Station, year, component |
| fact_land_monthly | 24,824 | Year, month, Land, station type, component |
| fact_daily_national | 21,197 | Day, component |

Behind these aggregates sits the full Gold star schema:
fact_measurements (3,966,298 daily means) and fact_measurements_8h
(1,249,542 maximum 8 hour means) joining to dim_station,
dim_component and dim_date. The web Data Model page
(`dashboard/model.html`) shows that schema. Power BI gets the
dashboard grain aggregates so the file stays light and every visual
still recomputes from data, not from typed numbers.

## Relationships to create

All single direction, dimension to fact, cardinality one to many.

- `dim_station[station_key]` to `fact_station_annual[station_key]`
- `dim_component[component_code]` to `fact_station_annual[component_code]`
- `dim_component[component_code]` to `fact_land_monthly[component_code]`
- `dim_component[component_code]` to `fact_daily_national[component_code]`
- `dim_date[date_key]` to `fact_daily_national[date_key]`

`fact_land_monthly` carries `land` and `station_type` as columns, so
the Land and station type slicers for the monthly panels come from
that table directly. The station panels take Land and station type
from `dim_station`. Keep both slicer sets synced across pages, and
label them so the reader knows which grain each page uses. Year
slicers use the `year` column on each fact. Mark `dim_date` as the
date table if you add time intelligence measures of your own.

## Slicers, same as the web dashboard

- Year: single select, default 2025.
- Land: single select with an All option, default All. Values are
  the 16 Laender plus UBA, the federal rural network.
- Station type: All, traffic, background, industry. Default All.
- Component: PM10, PM2.5 (code PM2), NO2, O3, SO2, CO. Default PM10.
  Q2 is always NO2, Q3 always PM10 exceedance, Q9 always spring NO2
  and PM10, Q11 always ozone. Every other panel follows the slicers.

## Rules the model must keep

- Means are weighted by measurement counts. Never average the
  monthly means without weights, months and Länder have different
  station counts.
- Station rankings filter `reported_days >= 300`. Without it, one
  day stations top the 2025 PM10 table.
- Missing is absent, never zero. Use DIVIDE in every share measure.
- CO is mg/m3, everything else is ug/m3. O3 and CO are maximum
  8 hour means, the rest are daily means. Label the scope on every
  visual subtitle.
