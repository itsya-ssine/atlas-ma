-- Region x year time series of air traffic (ONDA) and tourism (Ministry of Tourism), for
-- charts. Every region appears for every year either source covers. A null means the
-- source has no figure for that year or region; it is not a zero (ADR 0004).
with

regions as (
    select * from {{ ref('regions') }}
),

air_traffic as (
    select * from {{ ref('int_air_traffic') }}
),

tourism as (
    select * from {{ ref('int_tourism') }}
),

years as (
    select year from air_traffic
    union
    select year from tourism
),

grid as (
    select
        regions.region_code,
        regions.name_fr,
        years.year
    from regions
    cross join years
),

joined as (
    select
        grid.region_code,
        grid.name_fr,
        grid.year,
        air_traffic.passengers,
        tourism.nuitees,
        tourism.beds,
        -- Null for years outside the tourism series (before 2012, after 2020).
        tourism.n_destinations_nuitees > 0 as tourism_covered
    from grid
    left join air_traffic
        on grid.region_code = air_traffic.region_code
        and grid.year = air_traffic.year
    left join tourism
        on grid.region_code = tourism.region_code
        and grid.year = tourism.year
)

select * from joined
