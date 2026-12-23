# Layout Spec: Germany Air Quality (Power BI)

Rebuild spec that mirrors the web dashboard (`dashboard/index.html`)
panel for panel, so the .pbix and the web page tell the same story
with the same definitions. Measures are in `DAX_measures.md`,
questions and verified answers in `../QUESTIONS.md`, relationships
in `model_diagram.md`.

## Page setup

- Canvas 16:9 (1280 x 720), four pages: **Trend and Limits** (Q1 to
  Q6), **Season and Events** (Q7 to Q11), **Stations and
  Distribution** (Q12 to Q16), **Coverage and Change** (Q17 to Q20).
  The web page is one scrolling page. Power BI splits it so no
  visual is squeezed. Add the Data Model and Pipeline pages from the
  web edition as two extra pages with the star schema diagram and
  the medallion flow as images or shapes, so the .pbix carries the
  engineering story too.
- Slicers on every page, synced: Year (single select, default 2025),
  Land (default All), Station type (default All), Component
  (default PM10). Q2 keeps a visual level filter component NO2, Q3
  component PM10, Q11 component O3, whatever the component slicer
  says. Say so in each subtitle.
- KPI cards across the top of page 1: Weighted Mean with unit,
  Stations Reporting, Measurements, Exceedance Station Days, Worst
  Station Mean, Mean Change Since 2016 %. The web page shows the
  same six.
- Footer on every page: "Source: Umweltbundesamt Luftdaten API v4.
  Missing measurements are absent, never zero. Station rankings
  require 300 reported days."
- Every visual carries a one line statistics subtitle with the
  headline number for the current slicer choice, matching the web
  page statlines.

## Page 1: Trend and Limits

| Panel | Visual | Fields | Notes |
|---|---|---|---|
| Q1 annual trend | Line chart | X year, Y Weighted Mean, legend station_type | Ignore the year slicer on this visual so all years show. Annotate NO2 25.0 to 15.2 when NO2 is selected |
| Q2 NO2 breaches | Column chart | X year, Y NO2 Breaching Stations | Visual filter component NO2. Zero years in green, breach years in red |
| Q3 PM10 exceedance by Land | Horizontal bar | Y land, X Exceedance Station Days | Visual filter component PM10. Highlight the selected Land |
| Q4 top 10 stations | Horizontal bar | Y station_name, X annual_mean, top 10 | Filter reported_days >= 300. Colour by station_type, tooltip Land and reported days |
| Q5 roadside premium | Grouped column | X year, Y Weighted Mean, legend station_type | Subtitle states the traffic premium for the selected year |
| Q6 Land ranking | Horizontal bar | Y land, X Weighted Mean | Sort descending. Subtitle states the gap to the cleanest Land |

## Page 2: Season and Events

| Panel | Visual | Fields | Notes |
|---|---|---|---|
| Q7 monthly trend | Line chart | X year month, Y Weighted Mean plus a 3 month rolling measure | All 120 months, ignore the year slicer |
| Q8 seasonality | Matrix | Rows year, columns month, values Weighted Mean | Conditional formatting colour scale. Month sorted by month number |
| Q9 lockdown spring | Grouped column | Category component and type, Y Weighted Mean, legend year 2019 to 2021 | Visual filter month in 3, 4, 5 and component in NO2, PM10 |
| Q10 weekend effect | Grouped column | X year, Y weekday and weekend means | Needs a weekday split. Add a small table from sql/analytics/11_weekend_effect.sql output, or a calculated column route in Power Query. The web page grain is national |
| Q11 ozone by setting | Column chart | X station_setting, Y summer Weighted Mean | Needs setting at monthly grain. fact_land_monthly carries type, not setting, so add the setting aggregate from the warehouse or read Q11 from fact_station_annual joined to dim_station setting for the summer approximation and label it. The exact web numbers come from the setting monthly grain in data.json |

## Page 3: Stations and Distribution

| Panel | Visual | Fields | Notes |
|---|---|---|---|
| Q12 station map | Map or scatter | Latitude and longitude from dim_station, size annual_mean, legend station_type | Tooltip station name, Land, reported days |
| Q13 percentiles | Bar with error style range | Y land, X median to 99th percentile | Percentiles need daily grain. The web page precomputes them from the warehouse. In Power BI, add a percentile aggregate table from sql/analytics/22_percentiles_by_land.sql, or connect the DuckDB warehouse through ODBC and compute PERCENTILEX over the daily fact |
| Q14 worst days | Table | date, National Daily Mean, stations, stations above reference | Top 10 by National Daily Mean, component and year slicers applied |
| Q15 exceedance treemap | Treemap | Group land, values Exceedance Station Days | Subtitle warns that big Länder run more stations |
| Q16 completeness | Bar | Y land, X Completeness % | Sort descending, data labels as percent with one decimal |

## Page 4: Coverage and Change

| Panel | Visual | Fields | Notes |
|---|---|---|---|
| Q17 coverage | Line chart | X year, Y Stations Reporting, legend component | PM2.5 growth 144 to 354 is the story, annotate it |
| Q18 correlation | Scatter chart | X background monthly mean, Y traffic monthly mean | Build two measures with station_type filters. Subtitle states r and the average premium from the web page, r = 0.97 and 4.5 ug/m3 for PM10 |
| Q19 improvers | Horizontal bar | Y station_name, X mean change 2016 to 2025 | Filter reported_days >= 300 in both years. Green for falls, red for rises |
| Q20 Land slope | Line chart, two points | X previous year and selected year, Y Weighted Mean, one line per Land | Highlight the selected Land, grey the rest |

## Formatting

- Colours match the web page: accent blue #1d4ed8, teal #0e7490,
  traffic red #dc2626, background green #059669, industry amber
  #d97706.
- Means show one decimal, CO two decimals. Counts use thousand
  separators. Shares show one decimal percent.
- Axis titles always carry the unit and the scope, for example
  "PM10 annual mean (ug/m3, daily mean)" or "O3 summer mean (ug/m3,
  maximum 8 hour mean)".
