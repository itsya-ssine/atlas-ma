select region_code, st_isvalidreason(geom) as reason
from {{ ref('int_regions') }}
where not st_isvalid(geom)
