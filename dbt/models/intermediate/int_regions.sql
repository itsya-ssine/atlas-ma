{{ config(indexes=[{'columns': ['geom'], 'type': 'gist'}]) }}

-- The 12 regions (seed) with their OSM boundary. Joined on the relation id, never on names.
with

regions as (
    select * from {{ ref('regions') }}
),

boundaries as (
    select * from {{ ref('stg_osm__boundaries') }}
),

joined as (
    select
        regions.region_code,
        regions.name_fr,
        regions.name_ar,
        regions.osm_relation_id,
        boundaries.geom,
        -- geography: geodesic area in m² (ADR 0002)
        st_area(boundaries.geom::geography) / 1e6 as area_km2
    from regions
    inner join boundaries on regions.osm_relation_id = boundaries.osm_relation_id
)

select * from joined
