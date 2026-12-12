-- Overnight stays and classified hotel beds per region and year (2012-2020). The
-- Ministry's destinations cover only some regions: a region with no destination gets
-- null ("not covered"), not 0, because its tourism is unmeasured rather than absent.
with

regions as (
    select * from {{ ref('regions') }}
),

destinations as (
    select * from {{ ref('tourism_destinations') }}
),

nuitees as (
    select * from {{ ref('stg_tourism__nuitees_destination') }}
),

capacity as (
    select * from {{ ref('stg_tourism__capacity_destination') }}
),

nuitees_by_region as (
    select
        destinations.region_code,
        nuitees.year,
        sum(nuitees.nuitees) as nuitees,
        count(*) as n_destinations_nuitees
    from nuitees
    inner join destinations on nuitees.destination_label = destinations.destination_label
    group by destinations.region_code, nuitees.year
),

beds_by_region as (
    select
        destinations.region_code,
        capacity.year,
        sum(capacity.beds) as beds,
        count(*) as n_destinations_beds
    from capacity
    inner join destinations on capacity.destination_label = destinations.destination_label
    group by destinations.region_code, capacity.year
),

grid as (
    select
        regions.region_code,
        years.year
    from regions
    cross join (
        select year from nuitees
        union
        select year from capacity
    ) as years
),

joined as (
    select
        grid.region_code,
        grid.year,
        nuitees_by_region.nuitees,
        beds_by_region.beds,
        coalesce(nuitees_by_region.n_destinations_nuitees, 0) as n_destinations_nuitees,
        coalesce(beds_by_region.n_destinations_beds, 0) as n_destinations_beds
    from grid
    left join nuitees_by_region
        on grid.region_code = nuitees_by_region.region_code
        and grid.year = nuitees_by_region.year
    left join beds_by_region
        on grid.region_code = beds_by_region.region_code
        and grid.year = beds_by_region.year
)

select * from joined
