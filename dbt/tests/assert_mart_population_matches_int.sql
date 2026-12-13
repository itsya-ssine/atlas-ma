-- mart_region_indicators carries the whole RGPH 2024 population: its regions add up to
-- int_population (which is itself checked against the published national total).
select
    (select sum(population_2024) from {{ ref('mart_region_indicators') }}) as mart_total,
    (select sum(population) from {{ ref('int_population') }}) as int_total
where
    (select sum(population_2024) from {{ ref('mart_region_indicators') }})
    is distinct from (select sum(population) from {{ ref('int_population') }})
