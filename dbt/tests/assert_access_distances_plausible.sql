-- Morocco's settlements are never more than a few hundred km from a hospital: Dakhla-Oued
-- Ed-Dahab's southern tip is the extreme. 600 km or more points to a broken geometry or a
-- distance computed in degrees instead of metres (ADR 0002).
select feature_id, name, region_code, distance_km
from {{ ref('int_settlement_hospital_access') }}
where distance_km >= 600
