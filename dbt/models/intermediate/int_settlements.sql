{{ config(indexes=[{'columns': ['geom'], 'type': 'gist'}, {'columns': ['region_code']}]) }}

-- Cities, towns and villages as points, with their region. Which of them count as a
-- "town" for the access indicators is decided in the marts (phase 4).
with

settlements as (
    select * from {{ ref('stg_osm__features') }}
    where category = 'settlement'
),

regions as (
    select * from {{ ref('int_regions') }}
),

-- A place can be mapped both as a node and as an area. A city area also covers many
-- village nodes, so only drop an area when it covers a node of the same place and name;
-- the node is kept because it marks the centre.
duplicate_areas as (
    select distinct area.feature_id
    from settlements as area
    inner join settlements as node
        on not node.is_area
        and node.tags ->> 'place' = area.tags ->> 'place'
        and node.name = area.name
        and st_covers(area.geom, node.geom)
    where area.is_area
),

deduplicated as (
    select settlements.*
    from settlements
    left join duplicate_areas on settlements.feature_id = duplicate_areas.feature_id
    where duplicate_areas.feature_id is null
),

with_region as (
    select
        deduplicated.feature_id,
        deduplicated.osm_type,
        deduplicated.osm_id,
        deduplicated.tags ->> 'place' as place,
        deduplicated.name,
        deduplicated.name_fr,
        deduplicated.name_ar,
        -- OSM population tags are free text; keep plain integers only.
        case
            when deduplicated.tags ->> 'population' ~ '^\d+$'
                then (deduplicated.tags ->> 'population')::bigint
        end as population_osm,
        deduplicated.is_area,
        region.region_code,
        deduplicated.point_geom as geom,
        deduplicated.source_file
    from deduplicated
    -- Same rule as int_facilities: inside one of the 12 regions, ties broken by code.
    inner join lateral (
        select regions.region_code
        from regions
        where st_covers(regions.geom, deduplicated.point_geom)
        order by regions.region_code
        limit 1
    ) as region on true
)

select * from with_region
