-- For each year, the regions add up to ONDA's national TOTAL row: no airport was lost
-- between the source and the regions.
with

traffic as (
    select * from {{ ref('stg_onda__airport_traffic') }}
),

regions as (
    select * from {{ ref('int_air_traffic') }}
),

onda_total as (
    select year, passengers
    from traffic
    where is_total
),

summed as (
    select year, sum(passengers) as passengers
    from regions
    group by year
)

select
    coalesce(onda_total.year, summed.year) as year,
    onda_total.passengers as onda_total,
    summed.passengers as regions_total
from onda_total
full outer join summed on onda_total.year = summed.year
where onda_total.passengers is distinct from summed.passengers
