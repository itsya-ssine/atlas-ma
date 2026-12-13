# ADR 0003: OSM facility definitions

- Status: accepted
- Date: 2026-12-11

## Context
OSM tagging is free-form: the same kind of place can be tagged several ways, and one
facility is often mapped more than once. The indicators (facilities per 100k inhabitants,
distance to the nearest hospital) need a fixed definition of what counts. The rules below
are implemented in `src/atlas_ma/osm/tags.py` (with unit tests) and in the dbt models
`int_facilities` and `int_settlements`.

## Decision

### Categories
| Category | Counts | Deliberately excluded |
|---|---|---|
| hospital | `amenity=hospital`, `healthcare=hospital` | `amenity=clinic`, `amenity=doctors`, `healthcare=clinic`, health centres |
| school | `amenity=school` | `amenity=kindergarten`, `university`, `college` |
| bus_stop | `highway=bus_stop`, `public_transport=platform` + `bus=yes` | platforms without `bus=yes` (tram, train) |
| settlement | `place=city`, `town`, `village` | `hamlet`, `suburb`, `neighbourhood` |

Hospital means a facility with inpatient beds. Clinics and primary health centres
(centres de santé) are a different level of care, and their OSM coverage is much more
uneven, so mixing them in would mostly measure mapping activity.

### Geometry
- Nodes are points. Closed ways and multipolygon relations are assembled into polygons,
  and are represented downstream by `st_pointonsurface` (a point guaranteed to lie inside).
- Open ways are skipped. In the 2026-12-10 extract there were 757: 380 are segments of
  region borders, 299 are bus platforms drawn as lines along the road (the stop is
  normally also mapped as a node), and 77 are tram or train platforms. No hospital or
  school was among them.

### Duplicates
- Facilities: a node inside an area of the same category is the same facility mapped
  twice (a name pin on a building footprint). The area is kept and the node dropped.
  224 nodes were dropped in the 2026-12-10 extract.
- Settlements: an area is dropped only if it covers a node with the same `place` value
  and the same name. The node is kept, because it marks the centre. The rule is stricter
  than for facilities because a city's area covers many village nodes.

### Scope
Only points inside the 12 regions (ADR 0001) are kept. The extract also covers Ceuta,
Melilla and strips of the neighbouring countries. A dbt test fails if more than 1 % of
features fall outside the regions without being inside another known boundary, which
would point to broken region polygons.

## Consequences
- The counts measure what is mapped in OSM, not what exists. Coverage is very uneven:
  in the 2026-12-10 extract, Dakhla-Oued Ed-Dahab has 2 hospitals and 5 bus stops, and
  Souss-Massa has 3,361 settlements against Laâyoune-Sakia El Hamra's 32.
- Bus stops are mapped mostly in large cities, so they are not a reliable national
  indicator. Phase 4 either limits them to urban areas or reports them with a caveat.
- Phase 4 should compare hospital and school counts with official figures (Ministry of
  Health health map, education statistics) before publishing per-capita indicators.
  Done in phase 5: `mart_osm_coverage`, ADR 0006.
