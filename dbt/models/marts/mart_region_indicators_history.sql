-- One snapshot of the key indicators per region for each distinct set of input files
-- (ADR 0006), so that a new load can be compared with the previous one
-- (mart_region_indicators_drift). A snapshot is identified by inputs_key, the hash of the
-- raw files the build used. A set of files already recorded is never inserted again:
-- rebuilding from the same files changes nothing, and first_seen_at keeps the time of the
-- first build. full_refresh is disabled so the history cannot be dropped by accident.
{{ config(
    materialized='incremental',
    unique_key=['inputs_key', 'region_code'],
    full_refresh=false
) }}

with

indicators as (
    select * from {{ ref('mart_region_indicators') }}
),

input_files as (
    select source_file from {{ ref('stg_osm__features') }}
    union
    select source_file from {{ ref('stg_osm__boundaries') }}
    union
    select source_file from {{ ref('stg_hcp__population_legale') }}
    union
    select source_file from {{ ref('stg_onda__airport_traffic') }}
    union
    select source_file from {{ ref('stg_tourism__nuitees_destination') }}
    union
    select source_file from {{ ref('stg_tourism__capacity_destination') }}
),

inputs as (
    select
        md5(string_agg(source_file, ',' order by source_file)) as inputs_key,
        string_agg(source_file, ', ' order by source_file) as input_files
    from input_files
),

snapshot as (
    select
        inputs.inputs_key,
        indicators.region_code,
        '{{ run_started_at }}'::timestamptz as first_seen_at,
        inputs.input_files,
        indicators.population_2024,
        indicators.n_hospitals,
        indicators.n_schools,
        indicators.n_bus_stops,
        indicators.n_towns,
        indicators.passengers_2019,
        indicators.passengers_2024,
        indicators.nuitees_2014,
        indicators.nuitees_2019,
        indicators.beds_2019
    from indicators
    cross join inputs
)

select * from snapshot
{% if is_incremental() %}
where inputs_key not in (select inputs_key from {{ this }})
{% endif %}
