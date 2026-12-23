-- Singular test: pollutant concentrations can never be negative.
select *
from {{ source('warehouse', 'fact_measurements') }}
where value < 0
