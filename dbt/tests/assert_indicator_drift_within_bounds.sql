-- Warns (does not fail) when the latest load moved a region's OSM facility counts by more
-- than var('drift_max_change'), or changed a published figure for a past year. Either can
-- be real (a mapping campaign, a revised edition): look at the rows, then accept or fix.
{{ config(severity='warn') }}

select *
from {{ ref('mart_region_indicators_drift') }}
where facility_counts_drifted
    or published_figures_changed
