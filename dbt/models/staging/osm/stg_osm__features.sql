-- One row per OSM object from the latest loaded extract.
with

source as (
    select * from {{ source('osm', 'osm_features') }}
),

latest_file as (
    -- Raw files are named <source>_<YYYY-MM-DD>_<sha>.osm.pbf: newest date wins,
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
        source.osm_type || source.osm_id as feature_id,
        source.osm_type,
        source.osm_id,
        source.category,
        source.name,
        source.tags ->> 'name:fr' as name_fr,
        source.tags ->> 'name:ar' as name_ar,
        source.tags,
        geometrytype(source.geom) <> 'POINT' as is_area,
        source.geom,
        -- Areas are represented by a point guaranteed to lie inside them.
        case
            when geometrytype(source.geom) = 'POINT' then source.geom
            else st_pointonsurface(source.geom)
        end as point_geom,
        source.source_file
    from source
    inner join latest_file on source.source_file = latest_file.source_file
)

select * from renamed
