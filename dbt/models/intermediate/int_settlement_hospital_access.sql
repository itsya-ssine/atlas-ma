{{ config(indexes=[{'columns': ['region_code']}]) }}

-- Every settlement with its nearest hospital and the straight-line geodesic distance to
-- it (ADR 0002). The nearest hospital can be in another region: people cross region
-- borders for care. "Town" (city, town) is the headline class; villages are kept as a
-- side figure because their mapping is very uneven between regions (ADR 0005).
with

settlements as (
    select * from {{ ref('int_settlements') }}
),

hospitals as (
    select * from {{ ref('int_facilities') }}
    where category = 'hospital'
),

-- KNN on the geography index: `<->` measures on a sphere, st_distance on the spheroid.
-- Take the 3 closest by `<->`, so that near-ties are settled by the exact distance.
candidates as (
    select
        settlements.feature_id,
        knn.hospital_feature_id,
        knn.hospital_region_code,
        st_distance(settlements.geom::geography, knn.geom::geography) as distance_m
    from settlements
    cross join lateral (
        select
            hospitals.feature_id as hospital_feature_id,
            hospitals.region_code as hospital_region_code,
            hospitals.geom
        from hospitals
        order by hospitals.geom::geography <-> settlements.geom::geography
        limit 3
    ) as knn
),

nearest as (
    select distinct on (feature_id)
        feature_id,
        hospital_feature_id,
        hospital_region_code,
        distance_m
    from candidates
    order by feature_id, distance_m, hospital_feature_id
),

joined as (
    select
        settlements.feature_id,
        settlements.osm_type,
        settlements.osm_id,
        settlements.place,
        case when settlements.place in ('city', 'town') then 'town' else 'village' end
            as settlement_class,
        settlements.name,
        settlements.name_fr,
        settlements.name_ar,
        settlements.region_code,
        settlements.geom,
        nearest.hospital_feature_id as nearest_hospital_feature_id,
        nearest.hospital_region_code as nearest_hospital_region_code,
        nearest.hospital_region_code <> settlements.region_code as is_cross_region,
        nearest.distance_m / 1000 as distance_km
    from settlements
    inner join nearest on settlements.feature_id = nearest.feature_id
)

select * from joined
