-- HCP RGPH 2024 legal population from the latest loaded file: national, region,
-- province and commune rows, by milieu.
with

source as (
    select * from {{ source('hcp', 'hcp_population_legale') }}
),

latest_file as (
    -- Raw files are named <source>_<YYYY-MM-DD>_<sha>.xlsx: newest date wins,
    -- then the most recent load if two files share a date.
    select source_file
    from source
    group by source_file
    order by
        substring(source_file from '_(\d{4}-\d{2}-\d{2})_')::date desc nulls last,
        max(loaded_at) desc
    limit 1
),

renamed as (
    select
        source.level,
        source.milieu,
        source.hcp_code,
        source.region_code,
        source.province_code,
        trim(source.label_fr) as label_fr,
        source.population,
        source.marocains,
        source.etrangers,
        source.menages,
        source.local_admin_estimate,
        2024 as census_year,
        source.source_file
    from source
    inner join latest_file on source.source_file = latest_file.source_file
)

select * from renamed
