# Headline findings (full warehouse, 2016 to 2025)

Every number below comes from a query in sql/analytics/ run
against the rebuilt Gold warehouse, or from the supplementary
component-split queries listed in scripts/stage3_report.py.
Warehouse: 5,215,840 Gold fact rows, 512 reporting stations,
2016-01-02 to 2025-12-31. EU limits used: NO2 annual mean
40 ug/m3, PM10 daily mean 50 ug/m3 with at most 35 exceedance
days per station-year.

## Is German air getting cleaner? Yes, clearly

- National PM10 annual mean: 17.9 ug/m3 (2016) to 14.7 ug/m3 (2025), down 18 percent.
- National NO2 annual mean: 25.0 ug/m3 (2016) to 15.2 ug/m3 (2025), down 39 percent.
- PM10 exceedance days (all stations, national total): 3,389 in 2017 (worst year), 188 in 2023 (best year), 1,107 in 2025.
- Biggest improvers (PM10 annual mean, stations with at least
  300 days in both 2016 and 2025):
  - Stuttgart Am Neckartor: 37.3 to 20.6 ug/m3 (-16.6).
  - Reutlingen Lederstraße-Ost: 27.5 to 16.7 ug/m3 (-10.8).
  - Köln Clevischer Ring: 26.5 to 16.1 ug/m3 (-10.4).
  - Hagen Graf-von-Galen-Ring: 26.3 to 16.8 ug/m3 (-9.5).
  - Leipzig Lützner Str.: 27.1 to 17.7 ug/m3 (-9.4).

## NO2 limit breaches: 204 station-years, then none

- 204 station-years breach the NO2 annual limit of 40 ug/m3
  (query 06). Breaches per year: 2016: 65, 2017: 54, 2018: 49, 2019: 28, 2020: 3, 2021: 2, 2022: 2, 2023: 1; 2024 and 2025: 0.
- Worst ever: Stuttgart Am Neckartor 2016, 81.9 ug/m3; then
  München/Landshuter Allee 2016, 79.8 ug/m3. Every breach is
  a traffic station.

## PM10 exceedance rule: only two station-years ever breach

- Exactly 2 station-years pass 35 PM10 exceedance days
  (query 13): Stuttgart Am Neckartor 2016 (60 days) and 2017
  (43 days). No other station-year in 2016 to 2025 breaches.
- Worst exceedance month ever (query 19): Baden-Wuerttemberg,
  January 2017, 329 exceedance days across its stations,
  monthly mean 35.3 ug/m3; the whole top 10 is January and
  February 2017 and 2018 (inversion winters).
- Worst single day nationally (query 14): 25 February 2021,
  national PM10 mean 67.4 ug/m3 with 306 stations over the
  50 ug/m3 daily limit.

## Lockdown spring 2020: NO2 fell, PM10 barely moved

Spring means (March to May), component-split supplementary
queries; query 09 mixes PM10 and NO2, so these split numbers
are the ones the dashboard uses:

- NO2 at traffic stations: 31.7 ug/m3 (2019) to 26.3 ug/m3 (2020), down 17 percent, then 25.8 ug/m3 (2021).
- NO2 at background stations: 13.4 to 12.0 ug/m3 (down 10 percent).
- PM10 at traffic stations: 19.2 to 18.1 ug/m3 (down 6 percent only), then 16.8 ug/m3 in 2021. Traffic NO2 tracks road
  traffic; PM10 is driven more by heating, dust and weather.

## Traffic vs background, and the weekend effect

- PM10 2025 (query 05): traffic stations 17.1 ug/m3 (125
  stations, 567 exceedance days), background 13.1 ug/m3 (234
  stations, 382 exceedance days). In 2016 the gap was
  21.6 vs 15.5 ug/m3.
- Traffic and background monthly PM10 move together: correlation
  0.97 over 120 months (query 21), average traffic premium
  4.5 ug/m3.
- Weekend effect at traffic stations (query 11): PM10 22.2
  ug/m3 on weekdays vs 20.0 on weekends in 2016; 17.6 vs 15.8
  in 2025. Weekends are about 10 percent cleaner in both years.

## Land rankings (PM10 annual mean, query 15)

- 2016: Berlin worst at 23.0 ug/m3, 12.2 ug/m3 above the
  cleanest Land.
- 2025: Berlin still worst at 18.0 ug/m3, Hamburg second at
  16.1, North Rhine-Westphalia third at 15.9. The UBA's own
  rural network is cleanest at 9.6 ug/m3.
- PM10 exceedance days by Land (query 02): North
  Rhine-Westphalia records the most in total (531 days in
  2017), because it has the most stations; per station-day
  Bavaria and Baden-Wuerttemberg run hotter (about 3.2 to
  3.3 percent of days over the limit in 2017).

## Ozone: rural stations peak higher than city stations

- Summer 2018 (query 07, 8 hour maximum scope): rural stations
  average 105.7 ug/m3, suburban 105.5, urban 101.1. The
  highest single 8 hour value that summer was 211 ug/m3 at an
  urban station, so the rural lead is in the average, not in
  the extreme.

## Data quality caveats (dashboard must show these)

- Query 04 ranks stations by annual mean without a minimum
  days filter, so its 2025 top two are stations with almost no
  data:
  - Ludwigsburg Schlossstraße (Baden-Württemberg), 2025 annual mean 62.0 ug/m3, only 1 day(s) reported.
  - Stuttgart Hauptstätter Straße (Baden-Württemberg), 2025 annual mean 35.0 ug/m3, only 1 day(s) reported.
  - Essen Gladbecker Straße (North Rhine-Westphalia), 2025 annual mean 25.2 ug/m3, only 351 day(s) reported.
  - Bremerhaven-Cherbourger Straße (Bremen), 2025 annual mean 23.5 ug/m3, only 92 day(s) reported.
  - Duisburg Kiebitzmühlenstraße (North Rhine-Westphalia), 2025 annual mean 22.4 ug/m3, only 350 day(s) reported.
  The honest worst 2025 station with real coverage is Essen
  Gladbecker Strasse, 25.2 ug/m3 over a full year with 21
  exceedance days. The dashboard top-10 must require a
  minimum of 300 reported days per year.
- PM2.5 coverage grew from 144 stations in 2016 to 354 in
  2025 (query 18); SO2 shrank from 137 to 94 stations.
  Long-run component comparisons must note the changing
  station mix.
- Completeness (query 20, PM10 station-days): Hamburg lowest
  at 67.6 percent, North Rhine-Westphalia 70.6 percent;
  Lower Saxony is best at 92.7 percent. Two Stuttgart traffic
  stations report a single PM10 day in the whole decade
  (query 08).
