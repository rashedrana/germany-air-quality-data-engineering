# Data Dictionary: Germany Air Quality

Gold star schema built by the SQL transforms in `sql/transforms/` from
the Umweltbundesamt Luftdaten API v4. Warehouse:
`warehouse/air_quality.duckdb` (gitignored, 172 MB), with a PostgreSQL
port in `postgres/` tested on a real PostgreSQL 16 server. Coverage
2 January 2016 to 31 December 2025. Units are ug/m3 except CO in
mg/m3. Missing measurements are absent rows, never zero.

## fact_measurements (3,966,298 rows)

One row per station, component and day, daily mean scope.

| Column | Type | Meaning |
|---|---|---|
| date_key | integer, foreign key | Day in YYYYMMDD form, joins to dim_date |
| station_key | integer, foreign key | API station id, joins to dim_station |
| component_key | integer, foreign key | Joins to dim_component |
| value | double | Daily mean concentration |
| quality_index | integer | API quality index as delivered |

Components present: PM10 (1,330,783 rows, 454 stations), NO2
(1,421,397 rows, 466 stations, daily means derived from hourly),
PM2.5 (837,103 rows, 379 stations, component code PM2 in the API),
SO2 (377,015 rows, 150 stations). 512 stations report in this fact.

## fact_measurements_8h (1,249,542 rows)

Same grain and columns as fact_measurements, maximum 8 hour mean
scope. Components present: O3 (949,145 rows, 311 stations) and CO
(300,397 rows, 115 stations). 374 stations report in this fact. The
scope split is deliberate: a daily mean and a maximum 8 hour mean are
different regulatory products.

## dim_station (2,404 rows)

| Column | Type | Meaning |
|---|---|---|
| station_key | integer, primary key | API station id |
| station_code | text | UBA station code, for example DEBW013 |
| station_name | text | Station name as published |
| station_city | text | City |
| network_code | text | Operating network code |
| land | text | Land from the operating network, 16 Laender plus UBA |
| station_type | text | traffic, background or industry |
| station_setting | text | urban, suburban or rural |
| longitude, latitude | double | Station coordinates |
| zip_code | text | Postcode |
| active_from, active_to | date | Operating period, active_to empty while running |
| is_active | boolean | Still operating, 1,177 stations |

524 stations report measurements in either fact. The rest are
historic stations kept for completeness of the dimension.

## dim_component (12 rows)

| Column | Type | Meaning |
|---|---|---|
| component_key | integer, primary key | Component id |
| component_code | text | PM10, PM2, NO2, O3, SO2, CO and six more |
| component_symbol | text | Display symbol with subscripts |
| unit | text | ug/m3, mg/m3 for CO, ng/m3 for the metals |
| component_name | text | Full name |

Six core components are loaded into the facts. The dimension keeps
all 12 API components so the model can grow without a rebuild. Note
the API code for PM2.5 is PM2.

## dim_date (3,652 rows)

| Column | Type | Meaning |
|---|---|---|
| date_key | integer, primary key | YYYYMMDD |
| date | timestamp | Calendar date |
| year, month, day_of_month, quarter | integer | Calendar parts |
| month_name, weekday_name | text | Names for labels |
| is_weekend | boolean | Saturday or Sunday |
| season | text | winter, spring, summer or autumn |

The API daily scope has no 1 January row, so the calendar starts on
2 January 2016. Completeness is measured against the days in this
table.

## Dashboard grain aggregates (Power BI CSVs in powerbi/data/)

| File | Rows | Grain |
|---|---|---|
| dim_station.csv | 2,404 | One row per station |
| dim_component.csv | 12 | One row per component |
| dim_date.csv | 3,652 | One row per day |
| fact_station_annual.csv | 15,250 | Station, year, component: annual mean, reported days, exceedance days, maximum daily value |
| fact_land_monthly.csv | 24,824 | Year, month, Land, station type, component: monthly mean, measurements, exceedance days, stations reporting |
| fact_daily_national.csv | 21,197 | Day, component: national mean, stations reporting, stations above the reference value |

Exceedance days in the aggregates count station days above the
component reference value: PM10 50, PM2.5 25 (WHO daily guideline,
not an EU limit), NO2 40 (annual limit value used as a daily
reference), O3 120, SO2 125, CO 10 mg/m3.

## Quirks kept visible

- Daily timestamps arrive stamped at 11:00. Silver takes the calendar
  date as the measurement date.
- The API delivers null values. Silver drops them and the run
  records keep the counts.
- Two Stuttgart traffic stations report a single PM10 day in the
  whole decade. Rankings require at least 300 reported days.
- Current year values are provisional until the audited release each
  June.
