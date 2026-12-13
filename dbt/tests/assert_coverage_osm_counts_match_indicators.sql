-- The OSM counts in mart_osm_coverage are the same as the hospital and school counts in
-- mart_region_indicators, region by region: both marts describe the same facilities.
with

coverage as (
    select * from {{ ref('mart_osm_coverage') }}
),

indicators as (
    select * from {{ ref('mart_region_indicators') }}
),

indicator_counts as (
    select region_code, 'hospital' as category, n_hospitals as n from indicators
    union all
    select region_code, 'school' as category, n_schools as n from indicators
)

select
    coalesce(coverage.region_code, indicator_counts.region_code) as region_code,
    coalesce(coverage.category, indicator_counts.category) as category,
    coverage.osm_count,
    indicator_counts.n as indicator_count
from coverage
full outer join indicator_counts
    on coverage.region_code = indicator_counts.region_code
    and coverage.category = indicator_counts.category
where coverage.osm_count is distinct from indicator_counts.n
