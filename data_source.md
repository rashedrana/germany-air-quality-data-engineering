# Data source: UBA Luftdaten API v4

## Source

- Provider: Umweltbundesamt (German Federal Environment Agency, UBA), with the
  measuring networks of the 16 Laender.
- API base: `https://luftdaten.umweltbundesamt.de/api/air-data/v4`
- Format: JSON. Access: free, no account, no API key.
- Licence: data are published under dl-de/by-2-0 style attribution terms;
  the API itself names the source in every response:
  "Source: Umweltbundesamt (German Federal Environment Agency),
  https://www.umweltbundesamt.de/daten/luft/luftdaten".
- Coverage: measurements from 1 January 2016. Values for the current year
  are provisional; audited final data appear each June.

## Endpoints verified live on 2026-12-04

| Endpoint | Result |
|---|---|
| `GET /stations/json` | 2,404 stations (all historic), 1,177 with no end date (still active) |
| `GET /components/json` | 12 components: PM10, PM2.5, NO2, O3, SO2, CO, benzene, lead, benzo(a)pyrene, arsenic, cadmium, nickel |
| `GET /scopes/json` | 6 scopes: daily average, hourly average, max hourly, 8 hour average, max 8 hour, floating daily |
| `GET /networks/json` | 17 networks: the 16 Land networks plus the UBA network |
| `GET /stationtypes/json` | 3 types: background, industry, traffic |
| `GET /stationsettings/json` | 6 settings (urban, suburban, rural variants) |
| `GET /measures/json?component&scope&date_from&date_to` | All stations in one response per date range |
| `GET /transgressionslimits/json` | Returned HTTP 405 without parameters; not used in Stage 1 |

## API behaviour and quirks found while building Stage 1

1. **Bulk pull works.** Omitting the station parameter returns every station
   for the requested component, scope and date range. One month of PM10
   daily data is 11,640 rows (388 stations x 30 days), about 0.7 MB of JSON,
   in roughly 3.5 seconds. The pipeline therefore chunks by calendar month:
   12 requests for a full year. No pagination parameter exists, none was
   needed, and no rate limit was hit at this pace.
2. **Daily timestamps sit at midday.** Daily values arrive with a start
   timestamp of 11:00, so the Silver layer takes the calendar date of the
   timestamp as the measurement date.
3. **No 1 January row.** For the daily scope, a request for
   2023-01-01 to 2023-01-31 returns dates 2023-01-02 to 2023-01-31
   (30 days). A full year slice therefore has 364 distinct dates.
4. **Null values are delivered.** 2,659 of the 136,845 Bronze rows for
   PM10 2023 carried a null value (station reported, no valid measurement).
   Silver drops them; the count is recorded in docs/stage1_run.md.
5. **Station parameter accepts the station code** (for example DEBW013)
   and resolves it to the numeric station id in the response.
6. Measures responses are nested JSON:
   `{station_id: {date_start: [component_id, scope_id, value, date_end, quality_index]}}`.
7. **Scope availability is per component (found in Stage 2, 2026-12-05).**
   Probing all six scopes for all six core components showed there is NO
   daily-mean scope (scope 1) for NO2, O3 or CO: those requests return
   HTTP 200 with an empty data object for every month. NO2 publishes
   hourly values (scope 2) and the daily maximum of hourly values
   (scope 3); O3 and CO publish their daily product as the maximum
   8 hour mean (scope 5). PM10, PM2.5 and SO2 do publish scope 1.
   The pipeline therefore derives NO2 daily means from the hourly
   scope and loads O3 and CO at scope 5. Full detail in
   docs/stage2_run.md.
   The Bronze ingester flattens exactly this structure.

## Chunking strategy for the full backfill (Stage 2)

One request per component, scope and calendar month. For the daily scope,
11 years (2016 to 2026) x 12 months x 6 core components is about 790
requests and, at the Stage 1 rate, roughly 1 to 1.5 hours of polite
sequential pulling, producing an estimated 8 to 10 million Gold rows.
Hourly scopes are excluded from the warehouse by design (24x the volume,
no dashboard value); the 8 hour maximum scope is included for ozone only.
