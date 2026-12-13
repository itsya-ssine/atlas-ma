-- One row per region and category (hospital, school): the OSM count next to the latest
-- official count, and their ratio, to show how completely each region is mapped (ADR 0006).
-- Counts are compared as they are: neither side is adjusted.
with

regions as (
    select * from {{ ref('regions') }}
),

facilities as (
    select * from {{ ref('int_facilities') }}
),

official as (
    select * from {{ ref('official_facility_counts') }}
),

osm_counts as (
    select
        region_code,
        category,
        count(*) as osm_count
    from facilities
    where category in ('hospital', 'school')
    group by region_code, category
),

-- Each official type at its latest published year. Primary-school satellites are left
-- out: they are annexes of a primary school, not separate schools (ADR 0006).
latest_official as (
    select *
    from official
    where official_type <> 'public_primary_satellite'
        and year = (
            select max(latest.year)
            from official as latest
            where latest.official_type = official.official_type
        )
),

official_counts as (
    select
        region_code,
        category,
        sum(count) as official_count,
        sum(count) filter (where sector = 'public') as official_public_count,
        sum(count) filter (where sector = 'private') as official_private_count,
        max(year) as official_year,
        min(year) as official_year_min,
        string_agg(official_type, ' + ' order by official_type) as official_types
    from latest_official
    group by region_code, category
),

compared as (
    select
        regions.region_code,
        regions.name_fr,
        official_counts.category,
        coalesce(osm_counts.osm_count, 0) as osm_count,
        official_counts.official_count,
        official_counts.official_public_count,
        official_counts.official_private_count,
        official_counts.official_year,
        official_counts.official_year_min,
        official_counts.official_types,
        coalesce(osm_counts.osm_count, 0)::double precision
            / nullif(official_counts.official_count, 0) as coverage_ratio
    from regions
    inner join official_counts on regions.region_code = official_counts.region_code
    left join osm_counts
        on official_counts.region_code = osm_counts.region_code
        and official_counts.category = osm_counts.category
),

national as (
    select
        category,
        sum(osm_count)::double precision / nullif(sum(official_count), 0)
            as national_coverage_ratio
    from compared
    group by category
)

select
    compared.*,
    national.national_coverage_ratio,
    rank() over (
        partition by compared.category order by compared.coverage_ratio desc nulls last
    ) as coverage_rank
from compared
inner join national on compared.category = national.category
