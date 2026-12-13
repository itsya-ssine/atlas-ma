-- One row per region: facilities per capita, hospital access, air traffic and tourism,
-- with the year of each figure in its column name (ADR 0004, ADR 0005). Facility counts
-- are what OpenStreetMap has mapped, not official counts. Rates are plain ratios in
-- double precision (growth 0.5 = +50 %); null where the denominator is 0 or the source does not cover the
-- region.
with

regions as (
    select * from {{ ref('regions') }}
),

boundaries as (
    select * from {{ ref('int_regions') }}
),

population as (
    select * from {{ ref('int_population') }}
),

facilities as (
    select * from {{ ref('int_facilities') }}
),

access as (
    select * from {{ ref('int_settlement_hospital_access') }}
),

air_traffic as (
    select * from {{ ref('int_air_traffic') }}
),

tourism as (
    select * from {{ ref('int_tourism') }}
),

facility_counts as (
    select
        region_code,
        count(*) filter (where category = 'hospital') as n_hospitals,
        count(*) filter (where category = 'school') as n_schools,
        count(*) filter (where category = 'bus_stop') as n_bus_stops
    from facilities
    group by region_code
),

-- Per-capita rates, with every region present (0 facilities when none is mapped).
rates as (
    select
        regions.region_code,
        coalesce(facility_counts.n_hospitals, 0) as n_hospitals,
        coalesce(facility_counts.n_schools, 0) as n_schools,
        coalesce(facility_counts.n_bus_stops, 0) as n_bus_stops,
        coalesce(facility_counts.n_hospitals, 0)::double precision * 1e5
            / nullif(population.population, 0) as hospitals_per_100k,
        coalesce(facility_counts.n_schools, 0)::double precision * 1e5
            / nullif(population.population, 0) as schools_per_100k,
        -- Bus stops are mapped almost only in cities: urban population as denominator.
        coalesce(facility_counts.n_bus_stops, 0)::double precision * 1e5
            / nullif(population.population_urbain, 0) as bus_stops_per_100k_urban
    from regions
    left join population on regions.region_code = population.region_code
    left join facility_counts on regions.region_code = facility_counts.region_code
),

-- Pooled national rates (total facilities / total population), not a mean of regions.
national_rates as (
    select
        sum(rates.n_hospitals)::double precision * 1e5 / nullif(sum(population.population), 0)
            as hospitals_per_100k,
        sum(rates.n_schools)::double precision * 1e5 / nullif(sum(population.population), 0)
            as schools_per_100k
    from rates
    inner join population on rates.region_code = population.region_code
),

access_by_region as (
    select
        region_code,
        count(*) filter (where settlement_class = 'town') as n_towns,
        avg(distance_km) filter (where settlement_class = 'town') as town_hospital_km_mean,
        percentile_cont(0.5) within group (order by distance_km)
            filter (where settlement_class = 'town') as town_hospital_km_median,
        max(distance_km) filter (where settlement_class = 'town') as town_hospital_km_max,
        count(*) filter (where settlement_class = 'town' and distance_km > 50)::double precision
            / nullif(count(*) filter (where settlement_class = 'town'), 0)
            as share_towns_over_50km,
        count(*) filter (where settlement_class = 'village') as n_villages,
        percentile_cont(0.5) within group (order by distance_km)
            filter (where settlement_class = 'village') as village_hospital_km_median
    from access
    group by region_code
),

air as (
    select
        region_code,
        sum(passengers) filter (where year = 2019) as passengers_2019,
        sum(passengers) filter (where year = 2024) as passengers_2024
    from air_traffic
    where year in (2019, 2024)
    group by region_code
),

tourism_years as (
    select
        region_code,
        sum(nuitees) filter (where year = 2014) as nuitees_2014,
        sum(nuitees) filter (where year = 2019) as nuitees_2019,
        sum(beds) filter (where year = 2019) as beds_2019,
        sum(n_destinations_nuitees) filter (where year = 2019) as n_destinations_nuitees_2019,
        sum(n_destinations_beds) filter (where year = 2019) as n_destinations_beds_2019
    from tourism
    where year in (2014, 2019)
    group by region_code
),

joined as (
    select
        regions.region_code,
        regions.name_fr,
        regions.name_ar,
        boundaries.area_km2,

        population.population as population_2024,
        population.population_urbain as population_urbain_2024,
        population.population_urbain::double precision / nullif(population.population, 0)
            as urban_share_2024,
        population.population / nullif(boundaries.area_km2, 0) as density_per_km2_2024,

        rates.n_hospitals,
        rates.n_schools,
        rates.n_bus_stops,
        rates.hospitals_per_100k,
        rates.schools_per_100k,
        rates.bus_stops_per_100k_urban,
        rank() over (order by rates.hospitals_per_100k desc nulls last)
            as hospitals_per_100k_rank,
        rank() over (order by rates.schools_per_100k desc nulls last)
            as schools_per_100k_rank,
        rates.hospitals_per_100k / nullif(national_rates.hospitals_per_100k, 0)
            as hospitals_per_100k_vs_national,
        rates.schools_per_100k / nullif(national_rates.schools_per_100k, 0)
            as schools_per_100k_vs_national,

        coalesce(access_by_region.n_towns, 0) as n_towns,
        access_by_region.town_hospital_km_mean,
        access_by_region.town_hospital_km_median,
        access_by_region.town_hospital_km_max,
        access_by_region.share_towns_over_50km,
        coalesce(access_by_region.n_villages, 0) as n_villages,
        access_by_region.village_hospital_km_median,

        air.passengers_2019,
        air.passengers_2024,
        (air.passengers_2024 - air.passengers_2019)::double precision / nullif(air.passengers_2019, 0)
            as passengers_growth_2019_2024,
        air.passengers_2024::double precision / nullif(population.population, 0)
            as passengers_per_inhabitant_2024,

        coalesce(tourism_years.n_destinations_nuitees_2019, 0) > 0 as tourism_covered,
        tourism_years.nuitees_2014,
        tourism_years.nuitees_2019,
        (tourism_years.nuitees_2019 - tourism_years.nuitees_2014)::double precision
            / nullif(tourism_years.nuitees_2014, 0) as nuitees_growth_2014_2019,
        tourism_years.beds_2019,
        -- Only 2024 census population is loaded: a 2019 numerator over a 2024 denominator.
        tourism_years.nuitees_2019::double precision * 1000 / nullif(population.population, 0)
            as nuitees_per_1000_inhabitants_2019,
        -- Stays and beds cover the same area only when they come from the same
        -- destinations (Fès-Meknès does not: ADR 0004).
        case
            when tourism_years.n_destinations_nuitees_2019
                = tourism_years.n_destinations_beds_2019
                then tourism_years.nuitees_2019::double precision / nullif(tourism_years.beds_2019, 0)
        end as nuitees_per_bed_2019,

        (select max(source_file) from facilities) as osm_source_file
    from regions
    left join boundaries on regions.region_code = boundaries.region_code
    left join population on regions.region_code = population.region_code
    left join rates on regions.region_code = rates.region_code
    cross join national_rates
    left join access_by_region on regions.region_code = access_by_region.region_code
    left join air on regions.region_code = air.region_code
    left join tourism_years on regions.region_code = tourism_years.region_code
)

select * from joined
