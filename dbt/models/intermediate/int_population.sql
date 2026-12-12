-- RGPH 2024 legal population per region (seed regions, joined on region_code), with
-- the urban / rural split and the number of provinces and communes.
with

regions as (
    select * from {{ ref('regions') }}
),

population as (
    select * from {{ ref('stg_hcp__population_legale') }}
),

region_rows as (
    select
        region_code,
        census_year,
        sum(population) filter (where milieu = 'total') as population,
        sum(population) filter (where milieu = 'urbain') as population_urbain,
        sum(population) filter (where milieu = 'rural') as population_rural,
        sum(marocains) filter (where milieu = 'total') as marocains,
        sum(etrangers) filter (where milieu = 'total') as etrangers,
        sum(menages) filter (where milieu = 'total') as menages
    from population
    where level = 'region'
    group by region_code, census_year
),

subdivisions as (
    select
        region_code,
        count(*) filter (where level = 'province') as n_provinces,
        count(*) filter (where level = 'commune') as n_communes
    from population
    where level in ('province', 'commune') and milieu = 'total'
    group by region_code
),

joined as (
    select
        regions.region_code,
        region_rows.census_year,
        region_rows.population,
        region_rows.population_urbain,
        region_rows.population_rural,
        region_rows.marocains,
        region_rows.etrangers,
        region_rows.menages,
        subdivisions.n_provinces,
        subdivisions.n_communes
    from regions
    left join region_rows on regions.region_code = region_rows.region_code
    left join subdivisions on regions.region_code = subdivisions.region_code
)

select * from joined
