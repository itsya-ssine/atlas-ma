-- The per-region counts in mart_region_indicators add up to int_facilities, per category:
-- no facility is lost or double-counted by the joins.
with

mart as (
    select
        sum(n_hospitals) as n_hospitals,
        sum(n_schools) as n_schools,
        sum(n_bus_stops) as n_bus_stops
    from {{ ref('mart_region_indicators') }}
),

source as (
    select
        count(*) filter (where category = 'hospital') as n_hospitals,
        count(*) filter (where category = 'school') as n_schools,
        count(*) filter (where category = 'bus_stop') as n_bus_stops
    from {{ ref('int_facilities') }}
)

select mart.*, source.n_hospitals as src_hospitals, source.n_schools as src_schools,
    source.n_bus_stops as src_bus_stops
from mart
cross join source
where mart.n_hospitals <> source.n_hospitals
    or mart.n_schools <> source.n_schools
    or mart.n_bus_stops <> source.n_bus_stops
