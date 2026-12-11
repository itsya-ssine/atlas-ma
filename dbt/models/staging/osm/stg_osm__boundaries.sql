-- admin_level=4 boundaries from the latest loaded extract (same rule as stg_osm__features).
with

source as (
    select * from {{ source('osm', 'osm_boundaries') }}
),

latest_file as (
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
        source.osm_id as osm_relation_id,
        source.admin_level,
        source.ref,
        source.name,
        source.tags ->> 'name:fr' as name_fr,
        source.tags ->> 'name:ar' as name_ar,
        source.geom,
        source.source_file
    from source
    inner join latest_file on source.source_file = latest_file.source_file
)

select * from renamed
