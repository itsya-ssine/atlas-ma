-- Tourism figures are null exactly for the regions the source does not cover, never
-- silently zero or missing for a covered region (ADR 0004).
select region_code, tourism_covered, nuitees_2019, nuitees_per_1000_inhabitants_2019
from {{ ref('mart_region_indicators') }}
where tourism_covered = (nuitees_2019 is null)
    or tourism_covered = (nuitees_per_1000_inhabitants_2019 is null)
