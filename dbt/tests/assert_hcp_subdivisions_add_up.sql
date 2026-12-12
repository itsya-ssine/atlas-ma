-- Provinces add up to their region (each milieu) and communes to their province, so no
-- level was dropped or double counted by the parser.
with

population as (
    select * from {{ ref('stg_hcp__population_legale') }}
),

provinces_vs_region as (
    select
        'province->region' as check_name,
        r.region_code as code,
        r.milieu,
        r.population as expected,
        sum(p.population) as actual
    from population as r
    left join population as p
        on p.level = 'province'
        and p.region_code = r.region_code
        and p.milieu = r.milieu
    where r.level = 'region'
    group by r.region_code, r.milieu, r.population
),

communes_vs_province as (
    select
        'commune->province' as check_name,
        p.province_code as code,
        p.milieu,
        p.population as expected,
        sum(c.population) as actual
    from population as p
    left join population as c
        on c.level = 'commune'
        and c.province_code = p.province_code
    where p.level = 'province' and p.milieu = 'total'
    group by p.province_code, p.milieu, p.population
)

select * from provinces_vs_region where actual is distinct from expected
union all
select * from communes_vs_province where actual is distinct from expected
