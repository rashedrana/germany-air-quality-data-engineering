-- Mart: monthly mean per Land and component, the trend table behind the
-- dashboard time series page.
select
    dd.year,
    dd.month,
    ds.land,
    dc.component_code,
    round(avg(f.value), 2) as monthly_mean,
    count(*)               as measurements
from {{ source('warehouse', 'fact_measurements') }} f
join {{ source('warehouse', 'dim_station') }}   ds on ds.station_key   = f.station_key
join {{ source('warehouse', 'dim_component') }} dc on dc.component_key = f.component_key
join {{ source('warehouse', 'dim_date') }}      dd on dd.date_key      = f.date_key
group by dd.year, dd.month, ds.land, dc.component_code
