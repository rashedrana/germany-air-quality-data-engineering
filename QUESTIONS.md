# Business Questions and Chart Problem Solving
## Germany Air Quality: 20 questions, 20 visual types

Dataset: Umweltbundesamt Luftdaten API v4, official measurements of the
16 Land monitoring networks plus the UBA network. Gold star schema:
5,215,840 fact rows (3,966,298 daily means plus 1,249,542 maximum
8 hour means), 512 stations reporting daily values, 524 in either
scope, 2 January 2016 to 31 December 2025. Every answer below is
computed from `dashboard/data.json`, which `scripts/build_stage5.py`
builds from the warehouse with the totals asserted before writing.
Answers are stated for the dashboard defaults (PM10, 2025, all
Laender, all station types) unless the question fixes its own
component. The year, Land, station type and component slicers
recompute every panel.

**Definitions used throughout.** PM10, PM2.5 and SO2 are daily means.
NO2 daily means are derived from the hourly scope because the API
publishes no daily mean scope for NO2. O3 and CO are maximum 8 hour
means. Units are ug/m3 except CO in mg/m3. Reference values: NO2
annual limit 40, PM10 daily limit 50 with at most 35 exceedance days
per station and year, O3 maximum 8 hour target 120, SO2 daily limit
125, CO maximum 8 hour limit 10 mg/m3. PM2.5 above 25 uses the WHO
daily guideline as a reference line, not an EU limit. Station
rankings require at least 300 reported days in the year. Missing
measurements stay missing, never zero.

---

**Q1. Is German air actually getting cleaner?**
Visual: **Line chart** (annual mean by station type, 2016 to 2025).
Answer: Yes, clearly for traffic pollutants. NO2 fell from **25.0
ug/m3 in 2016 to 15.2 in 2025, down 39 percent**. PM10 fell from
**17.9 to 14.7, down 18 percent**. PM2.5 fell from 12.5 to 9.1.
Ozone is the exception: its maximum 8 hour mean rose from 65.6 to
70.2 with hotter summers. SQL: queries 03 and 15.

**Q2. Which stations breach the NO2 annual limit of 40, and when did
the list empty?**
Visual: **Column chart** (breaching stations per year).
Answer: **204 station years** breach in total: 65 in 2016, 54 in
2017, 49 in 2018, 28 in 2019, 3 in 2020, 2 in 2021, 2 in 2022, 1 in
2023, and **0 in 2024 and 2025**. Worst ever: Stuttgart Am Neckartor
2016 at 81.9 ug/m3, then München Landshuter Allee 2016 at 79.8.
Every breach was a traffic station. SQL: query 06.

**Q3. How many PM10 exceedance days does each Land record?**
Visual: **Horizontal bar ranking** (exceedance station days by Land).
Answer (2025): **1,107 exceedance station days** nationally, most in
North Rhine-Westphalia (272), then Saxony-Anhalt (150) and
Brandenburg (133), which also reflects how many stations a Land runs.
The worst year was 2017 with 3,389 nationally, the best 2023 with
188. Only two station years in the decade pass the EU allowance of
35 days: Stuttgart Am Neckartor 2016 (60) and 2017 (43). SQL:
queries 02 and 13.

**Q4. Which are the 10 worst stations each year?**
Visual: **Horizontal bar ranking with station type colour** (annual
mean, minimum 300 reported days).
Answer (PM10, 2025): **Essen Gladbecker Straße 25.2 ug/m3** over 351
days, then Duisburg Kiebitzmühlenstraße 22.4 and Berlin Mariendorfer
Damm 22.2. The 300 day minimum matters: without it, two Stuttgart
stations reporting a single day top the table at 62.0 and 35.0.
SQL: query 04, with the dashboard minimum added.

**Q5. How much worse is roadside air than background air?**
Visual: **Grouped column chart** (traffic, background and industry
annual means per year).
Answer (PM10, 2025): traffic **17.1 ug/m3** against background
**13.1**, a roadside premium of 4.0. In 2016 the gap was 21.6
against 15.5, so both levels fell and the premium narrowed a little.
SQL: query 05.

**Q6. Which Land has the dirtiest air, and how far above the
cleanest?**
Visual: **Stacked horizontal bar** (cleanest Land level plus the gap
above it).
Answer (PM10, 2025): **Berlin worst at 18.0 ug/m3**, Hamburg 16.1,
North Rhine-Westphalia 15.9. The UBA rural network is cleanest at
9.6, so Berlin sits 8.4 above the cleanest. Berlin was also worst in
2016 at 23.0. SQL: query 15.

**Q7. What does the monthly rhythm look like under the trend?**
Visual: **Area chart with a 3 month moving average line** (120
months).
Answer: PM10 and NO2 peak in winter inversion months, ozone peaks in
summer. The moving average shows the slow downward drift under the
seasonal wave. The worst exceedance month ever was January 2017 in
Baden-Württemberg, 329 exceedance station days at a monthly mean of
35.3 ug/m3. SQL: query 03.

**Q8. Winter against summer, month by month and year by year?**
Visual: **Heatmap** (year rows, month columns, monthly mean).
Answer: Winter months run hot for PM10 and NO2, summer months run
hot for ozone, and the whole grid cools from 2016 to 2025 for the
traffic pollutants. The heatmap makes the January and February 2017
and 2018 inversion winters visible at a glance. SQL: queries 12
and 19.

**Q9. What did the spring 2020 lockdown do?**
Visual: **Grouped column chart** (spring means 2019, 2020, 2021 for
NO2 and PM10 at traffic and background stations).
Answer: Traffic NO2 fell from **31.7 ug/m3 in spring 2019 to 26.3 in
spring 2020, down 17 percent**, then 25.8 in 2021. Background NO2
fell 10 percent. Traffic PM10 fell only from 19.2 to 18.1, down
6 percent. Traffic NO2 tracks road traffic. PM10 is driven more by
heating, dust and weather. SQL: query 09.

**Q10. How much cleaner are weekends?**
Visual: **Paired column chart** (weekday mean against weekend mean
per year).
Answer: At traffic stations, PM10 averaged **22.2 ug/m3 on weekdays
against 20.0 on weekends in 2016**, and **17.6 against 15.8 in
2025**. Weekends are about 10 percent cleaner in both years, so the
weekend effect survived the overall improvement. SQL: query 11.

**Q11. Where are the ozone summer peaks?**
Visual: **Column chart by station setting** (rural, suburban, urban
summer means).
Answer: Rural stations peak higher on average. In the hot summer of
2018 rural averaged **105.7 ug/m3**, suburban 105.5 and urban 101.1,
even though the single highest 8 hour value that summer, 211, was
urban. In summer 2025 the order held: rural 93.0, suburban 92.8,
urban 91.1. Ozone forms in sunshine and is consumed by fresh traffic
emissions in cities, so the countryside keeps more of it. SQL:
query 07.

**Q12. Where are the worst stations on the map?**
Visual: **Geographic scatter** (real station coordinates, colour by
station type, hover for name and annual mean).
Answer: 390 stations report PM10 in 2025. The dense western cluster
is the Rhine Ruhr area, and the worst annual means sit on traffic
stations in large cities, Essen and Duisburg at the top in 2025.
SQL: queries 01 and 04.

**Q13. What does the distribution look like beyond the mean?**
Visual: **Floating range bar** (median to 99th percentile by Land,
90th percentile dot).
Answer (Berlin PM10, 2025): median day **15.0 ug/m3**, 90th
percentile 31.0, 99th percentile 57.0. The annual mean of 18.0 hides
that tail, and the tail is where exceedance days live. SQL: query 22.

**Q14. Which were the worst pollution days?**
Visual: **Table** (top 10 national daily means in the selected
year, with stations above the reference value).
Answer: Worst PM10 day of the decade: **25 February 2021, national
mean 67.4 ug/m3 with 306 stations above the 50 limit**, an inversion
episode. In 2025 the worst day was 10 February at 47.5 with 148
stations above the limit. SQL: query 14.

**Q15. Which Länder carry the exceedance burden?**
Visual: **Treemap** (exceedance station days share by Land).
Answer (PM10, 2025): North Rhine-Westphalia carries about a quarter
of the 1,107 exceedance station days. Big Länder dominate because
they run more stations, so this panel must be read next to the rate
in Q3 and completeness in Q16, never alone. SQL: queries 02 and 19.

**Q16. How complete is the reporting?**
Visual: **Progress bars** (completeness percent by Land).
Answer (PM10, 2025): Berlin and Hamburg report most completely at
96.2 percent of possible station days, Rhineland-Palatinate least at
85.7 percent among Länder with PM10 stations. Sparse reporting is
why rankings require 300 days: two Stuttgart traffic stations report
a single PM10 day in the whole decade. SQL: queries 08 and 20.

**Q17. How has component coverage changed?**
Visual: **Multi line chart** (stations reporting per component and
year).
Answer: PM2.5 coverage grew from **144 stations in 2016 to 354 in
2025** as the network expanded. SO2 shrank from 137 to 94. NO2
reports from about 410 stations, PM10 from 390 in 2025. Any long run
comparison carries this changing station mix next to the real trend.
SQL: query 18.

**Q18. Do traffic and background stations move together?**
Visual: **Scatter chart** (monthly traffic mean against monthly
background mean, 120 months).
Answer: Yes, tightly. For PM10 the correlation is **r = 0.97** over
120 months with an average traffic premium of **4.5 ug/m3**. Weather
moves both series together, traffic adds a fairly constant layer on
top. SQL: query 21.

**Q19. Which stations improved most since 2016?**
Visual: **Diverging horizontal bar** (change 2016 to 2025, minimum
300 days in both years).
Answer (PM10): **Stuttgart Am Neckartor 37.3 to 20.6 ug/m3, down
16.6**, then Reutlingen Lederstraße-Ost down 10.8 and Köln Clevischer
Ring down 10.4. The biggest improver is the same station that once
breached both EU rules. SQL: query 10.

**Q20. Which Länder got better or worse against last year?**
Visual: **Slope chart** (one line per Land, previous year to
selected year).
Answer: The slope panel names the biggest rise and the biggest fall
for the selected year and component, and the Land slicer highlights
one line. Year to year moves are mostly weather, so this panel is a
prompt to check Q1 for the trend, not a verdict on its own. SQL:
queries 16 and 17.
