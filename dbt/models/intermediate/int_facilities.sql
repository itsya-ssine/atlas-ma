-- ADR 0002: distance queries (nearest hospital) run on geography, so they need an
-- expression index; dbt's `indexes` config only takes plain columns.
{{ config(
    indexes=[{'columns': ['geom'], 'type': 'gist'}, {'columns': ['region_code']}],
    post_hook="create index on {{ this }} using gist ((geom::geography))"
) }}

-- Hospitals, schools and bus stops as points, deduplicated, with their region.
with

features as (
    select * from {{ ref('stg_osm__features') }}
    where category in ('hospital', 'school', 'bus_stop')
),

regions as (
    select * from {{ ref('int_regions') }}
),

-- The same facility is often mapped twice: a node (name, details) and an area (footprint).
-- Keep the area, drop nodes that fall inside an area of the same category.
duplicate_nodes as (
    select distinct node.feature_id
    from features as node
    inner join features as area
        on area.is_area
        and area.category = node.category
        and st_covers(area.geom, node.geom)
    where not node.is_area
),

deduplicated as (
    select features.*
    from features
    left join duplicate_nodes on features.feature_id = duplicate_nodes.feature_id
    where duplicate_nodes.feature_id is null
),

with_region as (
    select
        deduplicated.feature_id,
        deduplicated.osm_type,
        deduplicated.osm_id,
        deduplicated.category,
        deduplicated.name,
        deduplicated.name_fr,
        deduplicated.name_ar,
        deduplicated.is_area,
        region.region_code,
        deduplicated.point_geom as geom,
        case when deduplicated.is_area then deduplicated.geom end as footprint_geom,
        deduplicated.source_file
    from deduplicated
    -- Inner join: points outside the 12 regions (Ceuta, Melilla, neighbouring countries,
    -- offshore) are out of scope. A point exactly on a shared border is covered by two
    -- regions: take one, deterministically.
    inner join lateral (
        select regions.region_code
        from regions
        where st_covers(regions.geom, deduplicated.point_geom)
        order by regions.region_code
        limit 1
    ) as region on true
)

select * from with_region
