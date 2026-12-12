-- Full-year commercial passengers per region and year. Airports are placed through the
-- seeds: ONDA label -> airport -> province -> region (codes, never names). Every region
-- appears every year; a region without traffic has 0 passengers.
with

regions as (
    select * from {{ ref('regions') }}
),

traffic as (
    select * from {{ ref('stg_onda__airport_traffic') }}
    where not is_total
),

labels as (
    select * from {{ ref('onda_airport_labels') }}
),

airports as (
    select * from {{ ref('airports') }}
),

provinces as (
    select * from {{ ref('provinces') }}
),

airport_traffic as (
    select
        provinces.region_code,
        traffic.year,
        airports.airport_id,
        traffic.passengers
    from traffic
    inner join labels on traffic.airport_label = labels.onda_label
    inner join airports on labels.airport_id = airports.airport_id
    inner join provinces on airports.province_code = provinces.province_code
),

by_region as (
    select
        region_code,
        year,
        sum(passengers) as passengers,
        count(*) filter (where passengers > 0) as n_airports_with_traffic
    from airport_traffic
    group by region_code, year
),

grid as (
    select
        regions.region_code,
        years.year
    from regions
    cross join (select distinct year from traffic) as years
),

joined as (
    select
        grid.region_code,
        grid.year,
        coalesce(by_region.passengers, 0) as passengers,
        coalesce(by_region.n_airports_with_traffic, 0) as n_airports_with_traffic
    from grid
    left join by_region
        on grid.region_code = by_region.region_code
        and grid.year = by_region.year
)

select * from joined
