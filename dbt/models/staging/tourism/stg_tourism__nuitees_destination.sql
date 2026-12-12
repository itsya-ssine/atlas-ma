-- Overnight stays in classified accommodation per destination and year, from the latest loaded file.
with

source as (
    select * from {{ source('tourism', 'tourism_nuitees_destination') }}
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
        trim(source.destination_label) as destination_label,
        source.year,
        source.value as nuitees,
        source.source_file
    from source
    inner join latest_file on source.source_file = latest_file.source_file
)

select * from renamed
