-- int_settlement_hospital_access inner-joins on the nearest hospital: fails if that drops
-- any settlement (e.g. no hospital at all in int_facilities).
select
    (select count(*) from {{ ref('int_settlements') }}) as n_settlements,
    (select count(*) from {{ ref('int_settlement_hospital_access') }}) as n_access
where
    (select count(*) from {{ ref('int_settlements') }})
    <> (select count(*) from {{ ref('int_settlement_hospital_access') }})
