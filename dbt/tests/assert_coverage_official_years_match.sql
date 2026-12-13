-- Each official count in mart_osm_coverage sums figures of a single year. When one official
-- type of a category is updated in the seed and another is not (e.g. 2025 public hospitals
-- with 2024 private clinics), official_count would mix years under one official_year:
-- update every type of the category together, or change the comparison (ADR 0006).
select region_code, category, official_year_min, official_year
from {{ ref('mart_osm_coverage') }}
where official_year_min <> official_year
