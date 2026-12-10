# ADR 0001: Region scope

- Status: accepted
- Date: 2026-12-10

## Context
Morocco's 2015 administrative scheme has 12 regions. Two of them
(Laâyoune-Sakia El Hamra, Dakhla-Oued Ed-Dahab) and part of a third (Guelmim-Oued Noun)
cover territory that boundary datasets handle differently: GADM puts Western Sahara in a
separate country file, and OSM tags it its own way.

## Decision
Include all 12 official regions, as defined by Morocco's 2015 administrative scheme and
used by HCP, ONDA and the Ministry of Tourism. That way the denominators (population) and
the statistical sources line up.

## Consequences
- The boundary source must provide all 12 regions. If it doesn't, we have to assemble
  them, for example by merging GADM's Morocco and Western Sahara files.
- The OSM extract must cover the southern regions. This needs to be verified for Geofabrik.
- The README states this scope explicitly.
