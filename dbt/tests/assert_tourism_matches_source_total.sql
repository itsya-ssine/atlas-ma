-- For each year, the regions add up to the sum of all destinations in the source, for
-- overnight stays and for beds: no destination was lost.
with

nuitees as (
    select year, sum(nuitees) as total
    from {{ ref('stg_tourism__nuitees_destination') }}
    group by year
),

beds as (
    select year, sum(beds) as total
    from {{ ref('stg_tourism__capacity_destination') }}
    group by year
),

regions as (
    select
        year,
        sum(nuitees) as nuitees,
        sum(beds) as beds
    from {{ ref('int_tourism') }}
    group by year
)

select regions.year, 'nuitees' as measure, nuitees.total as source_total, regions.nuitees as regions_total
from regions
left join nuitees on regions.year = nuitees.year
where regions.nuitees is distinct from nuitees.total

union all

select regions.year, 'beds' as measure, beds.total as source_total, regions.beds as regions_total
from regions
left join beds on regions.year = beds.year
where regions.beds is distinct from beds.total
