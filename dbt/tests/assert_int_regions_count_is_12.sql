-- ADR 0001: all 12 regions must have a boundary. Fails if any seed region found none.
select count(*) as n_regions
from {{ ref('int_regions') }}
having count(*) <> 12
