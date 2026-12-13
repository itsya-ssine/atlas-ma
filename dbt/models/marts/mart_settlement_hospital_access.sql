{{ config(indexes=[{'columns': ['geom'], 'type': 'gist'}, {'columns': ['region_code']}]) }}

-- One row per settlement with its nearest hospital, for maps. 'town' (OSM city or town)
-- is the headline class; 'village' coverage depends on mapping effort (ADR 0005).
with

access as (
    select * from {{ ref('int_settlement_hospital_access') }}
),

regions as (
    select * from {{ ref('regions') }}
),

hospitals as (
    select * from {{ ref('int_facilities') }}
    where category = 'hospital'
),

joined as (
    select
        access.feature_id,
        access.osm_type,
        access.osm_id,
        access.place,
        access.settlement_class,
        access.name,
        access.name_fr,
        access.name_ar,
        access.region_code,
        regions.name_fr as region_name_fr,
        access.nearest_hospital_feature_id,
        hospitals.name as nearest_hospital_name,
        access.nearest_hospital_region_code,
        access.is_cross_region,
        access.distance_km,
        access.geom
    from access
    inner join regions on access.region_code = regions.region_code
    inner join hospitals on access.nearest_hospital_feature_id = hospitals.feature_id
)

select * from joined
