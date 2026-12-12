-- ADR 0001: every intermediate stats model has all 12 regions (and for yearly models,
-- all 12 in every year).
with

counts as (
    select 'int_population' as model, census_year as year, count(*) as n_regions
    from {{ ref('int_population') }}
    group by census_year

    union all

    select 'int_air_traffic', year, count(*)
    from {{ ref('int_air_traffic') }}
    group by year

    union all

    select 'int_tourism', year, count(*)
    from {{ ref('int_tourism') }}
    group by year
)

select *
from counts
where n_regions <> 12
