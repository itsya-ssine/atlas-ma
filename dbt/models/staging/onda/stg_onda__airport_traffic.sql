-- ONDA full-year passengers per airport. Each year comes from the newest edition that
-- contains it (ONDA revises earlier figures), and within an edition from its latest file.
with

source as (
    select * from {{ source('onda', 'onda_airport_traffic') }}
),

file_years as (
    select
        year,
        source_file,
        edition_year,
        substring(source_file from '_(\d{4}-\d{2}-\d{2})_')::date as file_date,
        max(loaded_at) as loaded_at
    from source
    group by year, source_file, edition_year
),

chosen_file as (
    -- One file per year, so an airport missing from the newest edition is not filled in
    -- from an older one.
    select distinct on (year)
        year,
        source_file
    from file_years
    order by year, edition_year desc, file_date desc nulls last, loaded_at desc
),

renamed as (
    select
        trim(source.airport_label) as airport_label,
        source.year,
        source.passengers,
        source.is_total,
        source.edition_year,
        source.source_file
    from source
    inner join chosen_file
        on source.year = chosen_file.year
        and source.source_file = chosen_file.source_file
)

select * from renamed
