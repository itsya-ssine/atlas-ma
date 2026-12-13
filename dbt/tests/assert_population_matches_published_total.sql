-- The 12 regions add up to HCP's national row, which is the published RGPH 2024 legal
-- population (36,828,330), for the total and for each milieu.
with

population as (
    select * from {{ ref('stg_hcp__population_legale') }}
),

regions as (
    select * from {{ ref('int_population') }}
),

national as (
    select
        sum(population) filter (where milieu = 'total') as population,
        sum(population) filter (where milieu = 'urbain') as population_urbain,
        sum(population) filter (where milieu = 'rural') as population_rural
    from population
    where level = 'national'
),

summed as (
    select
        sum(population) as regions_population,
        sum(population_urbain) as regions_population_urbain,
        sum(population_rural) as regions_population_rural
    from regions
)

select national.*, summed.*
from national
cross join summed
where national.population <> 36828330
    or summed.regions_population <> national.population
    or summed.regions_population_urbain <> national.population_urbain
    or summed.regions_population_rural <> national.population_rural
