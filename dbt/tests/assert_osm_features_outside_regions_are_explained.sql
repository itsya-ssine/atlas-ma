-- Safety net for broken region polygons. Points outside the 12 regions are dropped by the
-- intermediate models; that is expected inside another admin_level=4 boundary of the
-- extract (Ceuta, Melilla). Fails if more than 1 % of features are outside the regions
-- with no such explanation.
with

features as (
    select * from {{ ref('stg_osm__features') }}
),

regions as (
    select * from {{ ref('int_regions') }}
),

other_boundaries as (
    select boundaries.*
    from {{ ref('stg_osm__boundaries') }} as boundaries
    left join regions on boundaries.osm_relation_id = regions.osm_relation_id
    where regions.osm_relation_id is null
),

unexplained as (
    select features.feature_id
    from features
    where not exists (
        select 1 from regions where st_covers(regions.geom, features.point_geom)
    )
    and not exists (
        select 1 from other_boundaries where st_covers(other_boundaries.geom, features.point_geom)
    )
)

select
    (select count(*) from unexplained) as unexplained,
    (select count(*) from features) as total
where (select count(*) from unexplained) > 0.01 * (select count(*) from features)
