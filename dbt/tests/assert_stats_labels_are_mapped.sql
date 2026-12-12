-- Every ONDA airport label and every tourism destination has a seed entry. A new spelling
-- in a future file fails here instead of silently dropping its traffic or overnight stays.
with

traffic as (
    select * from {{ ref('stg_onda__airport_traffic') }}
),

labels as (
    select * from {{ ref('onda_airport_labels') }}
),

destinations as (
    select destination_label from {{ ref('stg_tourism__nuitees_destination') }}
    union
    select destination_label from {{ ref('stg_tourism__capacity_destination') }}
),

destination_seed as (
    select * from {{ ref('tourism_destinations') }}
)

select distinct 'onda' as source, traffic.airport_label as label
from traffic
left join labels on traffic.airport_label = labels.onda_label
where not traffic.is_total and labels.onda_label is null

union all

select 'tourism' as source, destinations.destination_label as label
from destinations
left join destination_seed
    on destinations.destination_label = destination_seed.destination_label
where destination_seed.destination_label is null
