# ADR 0002: Metric computations (distances and areas)

- Status: accepted
- Date: 2026-12-11

## Context
Geometries are stored in EPSG:4326 (longitude/latitude in degrees). The indicators need
metric values: region areas in km² and distances in km (for example, from a town to the
nearest hospital). Degrees can't be used directly: one degree of longitude is about 100 km
at Dakhla (23.7°N) but only about 90 km at Tangier (35.8°N).

The usual answer is to project to a metric CRS, but none fits the whole country well
(all 12 regions, see ADR 0001):
- The extract runs from about 18.2°W to 1.0°W, so it crosses three UTM zones (28N, 29N,
  30N). A single UTM zone distorts more and more towards the edges.
- The national Merchich Lambert projections are split into zones (Nord Maroc EPSG:26191,
  Sud Maroc EPSG:26192, plus the zones further south). We would have to pick a zone per
  feature, and distances between zones get awkward.
- A custom projection centred on Morocco could keep either areas or distances accurate,
  but not both, and it is one more thing to maintain.

## Decision
Keep storing geometries in EPSG:4326. Compute every distance and area on PostGIS
`geography`, by casting with `geom::geography`. PostGIS then calculates them on the
WGS84 spheroid and returns metres or square metres.

- Areas: `st_area(geom::geography) / 1e6` gives km².
- Distances: `st_distance(a::geography, b::geography)` in metres.
- Filtering by radius: `st_dwithin(a::geography, b::geography, metres)`, which can use an index.
- Nearest neighbour: order by `a::geography <-> b::geography` (KNN on a geography index).
- Containment and joins (`st_covers`, `st_intersects`) stay in 4326 `geometry`, because
  they are topological and don't depend on the units.

Distances are straight-line (geodesic). Road-network distance is out of scope for now
(see open question 11 in docs/data_sources.md).

## Consequences
- The results are geodesic, so they hold everywhere in the country without picking a zone.
- `geography` is slower than planar maths. Tables queried by distance get an expression
  index, `create index … using gist ((geom::geography))`, so that `st_dwithin` and `<->`
  can use it.
- Only a few functions accept `geography`. Anything outside that set (for example
  `st_pointonsurface` or `st_union`) runs on `geometry` first, and the result is cast afterwards.
- Never call `st_distance` or `st_area` on a 4326 `geometry`: the result would be in
  degrees. Code review checks this.
