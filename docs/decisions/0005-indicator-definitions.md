# ADR 0005: Indicator definitions (marts)

- Status: accepted
- Date: 2026-12-13

## Context
The marts answer three questions: facilities per 100k inhabitants, how far the average
town is from the nearest hospital, and whether tourism and air traffic grow faster where
infrastructure is thin. That needs fixed answers to open question 11 in
`docs/data_sources.md` (what counts as a town; straight-line vs road distance). It also
settles the points ADR 0003 and ADR 0004 left to phase 4: bus stops, years, nulls and
growth rates. The facility counts come from OSM, and their coverage is uneven (ADR 0003).

## Decision

### Towns
A town is an OSM settlement with `place=city` or `place=town`. In the 2026-12-11 extract
that is 356 settlements across the 12 regions, and they give the headline figures (`town_*`
columns). Villages (`place=village`, 7,209) are reported as a separate figure
(`village_hospital_km_median`). They are not merged into the town figures because their
mapping depends on how much people have mapped: Souss-Massa has 3,322 villages,
Dakhla-Oued Ed-Dahab has 24.

### Distance to the nearest hospital
- It is the nearest OSM hospital (ADR 0003) anywhere in the 12 regions, not only in the
  settlement's own region, because people cross region borders for care. The result
  records the hospital's region and `is_cross_region`. 16 of the 356 towns have their
  nearest hospital in another region.
- The distance is straight-line and geodesic, on `geography` (ADR 0002). Road distance
  is out of scope: it would need a routing graph, and in the south the road network is
  sparse and poorly mapped.
- It is computed with a KNN on a geography index: the 3 closest hospitals by `<->`
  (sphere), then the exact `st_distance` (spheroid) picks among them. A dbt test checks
  the result against a brute-force minimum for every town.
- Per region, the mart reports the mean, median and maximum distance, and the share of
  towns more than 50 km away.

### Facilities per capita
- Hospitals and schools are counted per 100,000 inhabitants (RGPH 2024). The mart ranks
  regions on each rate (1 = most per inhabitant) and divides each region's rate by the
  pooled national rate, total facilities over total population (`*_vs_national`; below 1
  means thinner than the country as a whole).
- That rank and ratio are the "thin infrastructure" measure. There is no composite score:
  any weighting of hospitals against schools would be arbitrary.
- Bus stops are counted per 100,000 urban inhabitants, because they are mapped almost only
  in cities. They are kept out of the ranks and the national comparison and come with a
  coverage caveat.
- All counts are what OSM has mapped, not official figures. Comparing them with Ministry of
  Health and education statistics is phase 5 work.

### Years
- Population: RGPH 2024.
- Air traffic: 2019 (pre-COVID baseline) and 2024 (reference year), with growth from 2019
  to 2024 (ADR 0004).
- Tourism: 2019 for pressure and capacity, and growth from 2014 to 2019. That is a
  5-year window like air traffic's, and it avoids 2020.
- Every column of `mart_region_indicators` carries its year in its name. Tourism pressure
  (`nuitees_per_1000_inhabitants_2019`) divides by the 2024 population, the only census
  loaded. That is a known approximation.

### Rates, nulls and growth
- Rates are plain ratios in `double precision` (growth 0.5 = +50 %).
- A rate is null when its denominator is 0. Growth is null when the base year is 0, and
  it always sits next to both absolute values: Béni Mellal went from 764 to 40,790
  passengers.
- Tourism columns are null, not 0, for the 4 regions the source does not cover
  (`tourism_covered = false`). Stays per bed is only filled where stays and beds come
  from the same destinations (ADR 0004).
- `mart_region_year` keeps null for years a source does not cover. A null is never
  turned into 0.

## Consequences
- The access figures describe straight-line reach to a mapped hospital. Real travel
  distance is longer, and an unmapped hospital makes a region look worse.
- Rankings with 12 regions and OSM counts are indicative. The dashboard should show them
  with the caveats above, not as official statistics.
- Changing the reference years means renaming mart columns. That is deliberate: a column
  name never hides which year it holds.
