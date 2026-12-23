# DAX Measures: Germany Air Quality

Copy and paste measures for the Power BI rebuild of the web
dashboard. Load the six CSVs from `data/` and build the relationships
in `model_diagram.md` first.

Rules these measures follow, matching the web dashboard exactly:

- Means are weighted by measurement counts, never plain averages of
  precomputed means.
- Station rankings require at least 300 reported days in the year.
- Missing is blank, never zero. Every share uses DIVIDE.
- CO is mg/m3 and a maximum 8 hour mean. O3 is a maximum 8 hour
  mean. PM10, PM2.5, NO2 and SO2 are daily means, NO2 derived from
  hourly. Label scope and unit on every visual.

## Base measures (monthly grain, fact_land_monthly)

```dax
Measurements =
SUM ( fact_land_monthly[measurements] )

Weighted Mean =
DIVIDE (
    SUMX ( fact_land_monthly, fact_land_monthly[monthly_mean] * fact_land_monthly[measurements] ),
    [Measurements]
)

Exceedance Station Days =
SUM ( fact_land_monthly[exceedance_days] )

Exceedance Share % =
DIVIDE ( [Exceedance Station Days], [Measurements] )
```

`Weighted Mean` answers Q1, Q5, Q6, Q7, Q8, Q9, Q10 (with a weekday
split table of your own, see the layout spec note), Q18 and Q20,
sliced by year, Land, station type and component.
`Exceedance Station Days` answers Q3 and Q15.

## Station measures (fact_station_annual)

```dax
Stations Reporting =
DISTINCTCOUNT ( fact_station_annual[station_key] )

Worst Station Mean =
CALCULATE (
    MAX ( fact_station_annual[annual_mean] ),
    fact_station_annual[reported_days] >= 300
)

NO2 Breaching Stations =
CALCULATE (
    DISTINCTCOUNT ( fact_station_annual[station_key] ),
    fact_station_annual[component_code] = "NO2",
    fact_station_annual[annual_mean] > 40
)

PM10 Rule Breaches =
CALCULATE (
    COUNTROWS ( fact_station_annual ),
    fact_station_annual[component_code] = "PM10",
    fact_station_annual[exceedance_days] > 35
)
```

`NO2 Breaching Stations` answers Q2. It must read 65 for 2016 and 0
for 2024 and 2025 with no Land or type filter. `PM10 Rule Breaches`
must read 2 across all years, both Stuttgart Am Neckartor.
`Worst Station Mean` with a station name table visual answers Q4.

## Change measures

```dax
Mean 2016 =
CALCULATE ( [Weighted Mean], fact_land_monthly[year] = 2016 )

Mean Change Since 2016 % =
DIVIDE ( [Weighted Mean] - [Mean 2016], [Mean 2016] )

Mean Previous Year =
CALCULATE (
    [Weighted Mean],
    fact_land_monthly[year] = SELECTEDVALUE ( fact_land_monthly[year] ) - 1
)

Mean Change YoY =
[Weighted Mean] - [Mean Previous Year]
```

`Mean Change Since 2016 %` is the KPI card and the Q1 subtitle.
`Mean Change YoY` answers Q20. For Q19, put station name on the axis
with a 2016 measure and a 2025 measure built the same way from
fact_station_annual, filtered to reported_days >= 300 in both years,
and subtract.

## Completeness and coverage

```dax
Reported Station Days =
SUM ( fact_station_annual[reported_days] )

Completeness % =
DIVIDE (
    [Reported Station Days],
    [Stations Reporting] * 365
)
```

The 365 is the dashboard definition in rounded form: reported
station days over reporting stations times days in the year. The web
page divides by the exact days in dim_date for the selected year, so
expect differences of a tenth of a percent at most. Completeness
answers Q16. `Stations Reporting` by year and component answers Q17.

## Worst days (fact_daily_national)

```dax
National Daily Mean =
AVERAGE ( fact_daily_national[national_mean] )

Stations Above Reference =
SUM ( fact_daily_national[stations_above_threshold] )
```

Q14 is a table visual on date_key with `National Daily Mean`, sorted
descending, top 10 filter, component and year slicers applied. The
worst PM10 day of the decade must read 25 February 2021 at 67.4
ug/m3 with 306 stations above the reference.

## Question to measure map

| Question | Measure and visual |
|---|---|
| Q1 annual trend by type | Weighted Mean, line, legend station_type |
| Q2 NO2 breaches | NO2 Breaching Stations, column by year |
| Q3 PM10 exceedance by Land | Exceedance Station Days, PM10 filter, bar by land |
| Q4 top 10 stations | annual_mean table, reported_days >= 300, top 10 |
| Q5 traffic against background | Weighted Mean, grouped column by year and type |
| Q6 Land ranking | Weighted Mean by land, bar, gap to minimum in subtitle |
| Q7 monthly trend | Weighted Mean by year month, line with 3 month average |
| Q8 seasonality | Weighted Mean, matrix year by month, conditional formatting |
| Q9 lockdown spring | Weighted Mean, month in 3, 4, 5, years 2019 to 2021 |
| Q10 weekend effect | Weighted Mean from a weekday split, see layout note |
| Q11 ozone by setting | Weighted Mean needs setting, see layout note |
| Q12 station map | Map visual, latitude and longitude from dim_station |
| Q13 percentiles | Percentile measures need daily grain, see layout note |
| Q14 worst days | National Daily Mean table, top 10 |
| Q15 exceedance share | Exceedance Station Days, treemap by land |
| Q16 completeness | Completeness % by land, bar |
| Q17 coverage | Stations Reporting by year, line per component |
| Q18 correlation | Scatter of traffic and background monthly means |
| Q19 improvers | Station annual mean change 2016 to 2025, bar |
| Q20 Land slope | Weighted Mean previous year against selected year |

## 2025 check figures

With year 2025, Land All, station type All, component PM10:

- Weighted Mean: **14.7 ug/m3**
- Stations Reporting: **390**
- Exceedance Station Days: **1,107**
- Worst Station Mean: **25.2 ug/m3**, Essen Gladbecker Straße
- Mean Change Since 2016 %: **minus 18 percent**
- NO2 Breaching Stations for 2025: **0**, for 2016: **65**
- PM10 Rule Breaches across all years: **2**
- Land ranking PM10 2025: Berlin 18.0, Hamburg 16.1, UBA 9.6

If any check figure differs, a relationship or a filter is wrong.
Fix that before building pages.
