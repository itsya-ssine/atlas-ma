-- The latest snapshot of mart_region_indicators_history next to the previous one, per
-- region, with flags for changes worth a look (ADR 0006). Empty until two snapshots exist.
-- - Facility counts (OSM) move with every extract: flagged when they change by more than
--   var('drift_max_change') (0.2 = 20 %) of the previous count (at least 1).
-- - Population and past passengers, stays and beds are published figures for years that
--   are over: flagged when they change at all.
with

history as (
    select * from {{ ref('mart_region_indicators_history') }}
),

ranked_snapshots as (
    select
        inputs_key,
        dense_rank() over (order by first_seen_at desc, inputs_key) as snapshot_rank
    from (select distinct inputs_key, first_seen_at from history) as snapshots
),

latest as (
    select history.*
    from history
    inner join ranked_snapshots
        on history.inputs_key = ranked_snapshots.inputs_key
        and ranked_snapshots.snapshot_rank = 1
),

previous as (
    select history.*
    from history
    inner join ranked_snapshots
        on history.inputs_key = ranked_snapshots.inputs_key
        and ranked_snapshots.snapshot_rank = 2
),

compared as (
    select
        latest.region_code,
        previous.inputs_key as previous_inputs_key,
        latest.inputs_key as latest_inputs_key,
        previous.first_seen_at as previous_seen_at,
        latest.first_seen_at as latest_seen_at,
        previous.n_hospitals as previous_n_hospitals,
        latest.n_hospitals as latest_n_hospitals,
        previous.n_schools as previous_n_schools,
        latest.n_schools as latest_n_schools,
        previous.n_bus_stops as previous_n_bus_stops,
        latest.n_bus_stops as latest_n_bus_stops,
        (latest.n_hospitals - previous.n_hospitals)::double precision
            / greatest(previous.n_hospitals, 1) as hospitals_change,
        (latest.n_schools - previous.n_schools)::double precision
            / greatest(previous.n_schools, 1) as schools_change,
        (latest.n_bus_stops - previous.n_bus_stops)::double precision
            / greatest(previous.n_bus_stops, 1) as bus_stops_change,
        latest.population_2024 is distinct from previous.population_2024
            or latest.passengers_2019 is distinct from previous.passengers_2019
            or latest.passengers_2024 is distinct from previous.passengers_2024
            or latest.nuitees_2014 is distinct from previous.nuitees_2014
            or latest.nuitees_2019 is distinct from previous.nuitees_2019
            or latest.beds_2019 is distinct from previous.beds_2019
            as published_figures_changed
    from latest
    inner join previous on latest.region_code = previous.region_code
)

select
    *,
    greatest(abs(hospitals_change), abs(schools_change), abs(bus_stops_change))
        > {{ var('drift_max_change') }} as facility_counts_drifted
from compared
