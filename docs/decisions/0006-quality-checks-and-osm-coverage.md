# ADR 0006: Quality checks and OSM coverage

- Status: accepted
- Date: 2026-12-13

## Context
Until phase 5, quality meant the dbt tests run by each branch DAG. Three gaps remained:
- Nothing measured how complete the OSM facility counts are, although every indicator
  per capita depends on them (ADR 0003, ADR 0005, open question 2 in
  `docs/data_sources.md`).
- Nothing noticed when a new load moved the figures a lot, or changed a published
  figure for a past year.
- Raw files are meant to be immutable (CLAUDE.md), but nothing checked that they still
  are, and test results were only visible in task logs.

## Decision

### OSM coverage against official counts
- Official counts per region are typed by hand from the published tables into the dbt
  seed `official_facility_counts`. The sources only exist as PDFs, and the figures change
  once a year, so a parser would cost more than it saves. A second seed holds the national
  totals printed in the same tables, and a test checks that the 12 regions add up to them.
  This catches typing errors.
- Hospitals: Ministry of Health, "Santé en chiffres 2024". Public hospitals (tableau 32,
  "Total hôpitaux", without the network's support structures: dialysis centres, day
  clinics, blood transfusion centres) plus private clinics (tableau 35). Private clinics
  count because OSM `amenity=hospital` also covers them: many have beds, which is the
  ADR 0003 definition.
- Schools: HCP, "Annuaire statistique du Maroc 2022" (Ministry of Education data, school
  year 2021-2022). The count is public primary schools, collèges and lycées, plus private
  primary and qualifying schools. It is the newest regional breakdown found: the
  ministry's 2024-25 summary is national only.
- Primary-school satellites (13,157 small rural units attached to a school) are kept in
  the seed but left out of the comparison: they are annexes, not schools. Private
  collèges are not published per region. A private school that teaches several cycles
  can appear in two private tables.
- `mart_osm_coverage` reports, per region and category, the OSM count, the official
  count and their ratio. Neither side is adjusted: the ratio is the finding. In the
  2026-12-11 extract it is 0.77 for hospitals and 0.30 for schools nationally, from 0.48
  to 1.67 per region for hospitals and from 0.09 to 0.82 for schools. Ratios above 1 come
  from objects outside the Ministry of Health's count. In Guelmim-Oued Noun and
  Laâyoune-Sakia El Hamra (checked by name) these are military hospitals, plus mis-tagged
  objects: a pharmacy, an urban health centre, a care home for cancer patients, and
  unnamed objects. Facilities opened after the official year can add to this.
- Within a category, all official types must come from the same year: a test
  (`assert_coverage_official_years_match`) fails if the seed mixes years, so a partial
  update cannot silently sum, say, 2025 public hospitals with 2024 clinics.

### Drift between loads
- `mart_region_indicators_history` keeps one snapshot of the key region figures per
  distinct set of input files (the md5 of the raw file names), with the time of the first
  build that saw them. A set already recorded is not inserted again, so rebuilding is a
  no-op (idempotent). `full_refresh` is disabled on the model, so `--full-refresh` cannot
  drop the history by accident.
- `mart_region_indicators_drift` compares the latest snapshot with the previous one.
  The test `assert_indicator_drift_within_bounds` warns when:
  - an OSM facility count changes by more than 20 % (`var('drift_max_change')`), since
    OSM moves with every extract, but a jump that size usually means a mapping
    campaign, a tag change or a broken extract;
  - population 2024, passengers 2019/2024, stays 2014/2019 or beds 2019 change at all,
    because these are published figures for past years.
- It warns instead of failing: both can be real (an import, a revised edition). Someone
  has to look at the rows and decide.
- Snapshots are keyed by input files only. A change to the mart logic with the same files
  does not create a new snapshot, so drift does not cover logic changes: those are
  covered by code review and the unit tests.

### Raw file integrity
`atlas_ma.quality.raw_integrity` re-hashes every file in `data/raw/` against its
`.sha256` sidecar. It reports a changed file, a missing or malformed sidecar, a sidecar
without its file, and a name whose hash does not match. It only reads, and never repairs.

### Stored results and the `data_quality` DAG
- dbt keeps the rows that make each data test fail or warn (`store_failures`) in the
  `quality` schema, one table per test, replaced at each run.
- The daily `data_quality` DAG runs the integrity check and every dbt test, and records
  both in `quality.raw_file_checks` and `quality.test_results`, keyed by the Airflow run
  (re-recording a run replaces its rows). A failed or erroring test fails the run; a
  warning does not. dbt's artefacts for the run are deleted once recorded.
- CI builds the Airflow image and checks that every DAG imports.

## Consequences
- The per-capita indicators can now be read with their coverage: a region with few OSM
  schools per 100k and a school coverage of 0.1 is under-mapped, not under-equipped.
  The dashboard (phase 6) should show the two together.
- The official counts are a snapshot: refreshing them means typing a new year into the
  seed, for every type of a category. The comparison then picks the latest year of each
  type automatically. The coverage table in the README is copied from a run and must be
  updated by hand after new data.
- The schools figure compares a 2026 extract with 2021-22 counts, and the scopes do not
  match exactly (private collèges, kindergartens tagged as schools). Ratios are
  indicative, not corrections.
- The history depends on the warehouse volume. Dropping the volume loses it. It is not
  derived from the raw files and cannot be rebuilt.
- `store_failures` adds one table per data test (about 230) to `quality`. dbt drops and
  recreates a test's table at each run. If a branch DAG and `data_quality` run the same
  test at the same moment, one of them can fail on that table. Rerunning the failed
  task is enough.
- The integrity check re-hashes every raw file daily, so it takes longer as OSM extracts
  (about 245 MB each) pile up in `data/raw/`.
- The two source PDFs are not part of the pipeline and are not kept in `data/raw/`:
  `docs/data_sources.md` records their URL and sha256.
