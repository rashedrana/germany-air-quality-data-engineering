-- Staging model: Silver measurements with the calendar attributes joined in.
select
    m.station_id,
    m.component_id,
    m.measurement_date,
    m.value,
    m.quality_index,
    d.year,
    d.month,
    d.season
from {{ source('silver_layer', 'measurements') }} m
join {{ source('warehouse', 'dim_date') }} d
    on d.date = m.measurement_date
