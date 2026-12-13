-- Brute-force check of the KNN in int_settlement_hospital_access, for towns: no hospital
-- may be more than 1 m closer than the one chosen. (Villages use the same code path;
-- checking all ~7,000 of them against every hospital would be slow for no extra cover.)
with

access as (
    select * from {{ ref('int_settlement_hospital_access') }}
    where settlement_class = 'town'
),

hospitals as (
    select * from {{ ref('int_facilities') }}
    where category = 'hospital'
),

closest as (
    select
        access.feature_id,
        access.distance_km,
        min(st_distance(access.geom::geography, hospitals.geom::geography)) / 1000
            as true_min_km
    from access
    cross join hospitals
    group by access.feature_id, access.distance_km
)

select *
from closest
where distance_km - true_min_km > 0.001
