-- Neighbouring regions share borders, but their interiors must not overlap: an overlap
-- larger than 0.1 % of the smaller region would count its facilities twice.
with

regions as (
    select * from {{ ref('int_regions') }}
),

pairs as (
    select
        a.region_code as region_a,
        b.region_code as region_b,
        st_area(st_intersection(a.geom, b.geom)::geography) / 1e6 as overlap_km2,
        least(a.area_km2, b.area_km2) as smaller_km2
    from regions as a
    inner join regions as b
        on a.region_code < b.region_code
        and st_intersects(a.geom, b.geom)
)

select *
from pairs
where overlap_km2 > 0.001 * smaller_km2
