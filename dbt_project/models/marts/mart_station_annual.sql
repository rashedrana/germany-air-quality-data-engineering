-- Mart: one row per station and year with the headline KPIs the Power BI
-- dashboard shows: annual mean, exceedance days, reporting completeness.
select
    dd.year,
    ds.station_key,
    ds.station_name,
    ds.land,
    ds.station_type,
    dc.component_code,
    round(avg(f.value), 1)                                  as annual_mean,
    sum(case when f.value > 50 then 1 else 0 end)           as exceedance_days_over_50,
    count(*)                                                as days_reported
from {{ source('warehouse', 'fact_measurements') }} f
join {{ source('warehouse', 'dim_station') }}   ds on ds.station_key   = f.station_key
join {{ source('warehouse', 'dim_component') }} dc on dc.component_key = f.component_key
join {{ source('warehouse', 'dim_date') }}      dd on dd.date_key      = f.date_key
group by dd.year, ds.station_key, ds.station_name, ds.land, ds.station_type, dc.component_code
