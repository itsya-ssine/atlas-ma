-- Each official type and year has exactly the 12 regions, and they add up to the national
-- total printed in the source table (typed separately, so a typo in either shows up here).
with

counts as (
    select * from {{ ref('official_facility_counts') }}
),

totals as (
    select * from {{ ref('official_facility_totals') }}
),

per_type as (
    select
        official_type,
        year,
        count(distinct region_code) as n_regions,
        sum(count) as regional_sum
    from counts
    group by official_type, year
)

select
    coalesce(per_type.official_type, totals.official_type) as official_type,
    coalesce(per_type.year, totals.year) as year,
    per_type.n_regions,
    per_type.regional_sum,
    totals.national_count
from per_type
full outer join totals
    on per_type.official_type = totals.official_type
    and per_type.year = totals.year
where per_type.n_regions is distinct from 12
    or per_type.regional_sum is distinct from totals.national_count
