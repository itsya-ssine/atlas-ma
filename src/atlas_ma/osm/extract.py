"""Extract facilities and region boundaries from an OSM file (.osm.pbf or .osm XML).

One pass with pyosmium:
- tagged nodes become points;
- closed ways and multipolygon/boundary relations are assembled into (multi)polygons
  ("areas") by osmium's area assembler;
- open ways are skipped (counted in ``skipped``): a facility drawn as a line is rare
  and has no meaningful "inside".

Geometries are returned as hex-encoded WKB in EPSG:4326 (no SRID embedded).
"""

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import osmium
from osmium.filter import TagFilter

from atlas_ma.osm.tags import RELEVANT_TAGS, classify, is_region_boundary


@dataclass(frozen=True)
class OsmFeature:
    osm_type: str  # "n" node, "w" way, "r" relation
    osm_id: int
    category: str
    name: str | None
    tags: dict[str, str]
    geom_wkb: str


@dataclass(frozen=True)
class OsmBoundary:
    osm_id: int  # relation id
    admin_level: str
    name: str | None
    ref: str | None
    tags: dict[str, str]
    geom_wkb: str


@dataclass
class OsmExtract:
    features: list[OsmFeature] = field(default_factory=list)
    boundaries: list[OsmBoundary] = field(default_factory=list)
    skipped: Counter[str] = field(default_factory=Counter)


def extract(path: Path) -> OsmExtract:
    """Read ``path`` once and return its facilities, settlements and admin_level=4 boundaries."""
    wkb = osmium.geom.WKBFactory()
    out = OsmExtract()
    processor = (
        osmium.FileProcessor(path)
        .with_areas(TagFilter(*RELEVANT_TAGS))
        .with_filter(TagFilter(*RELEVANT_TAGS))
    )
    for obj in processor:
        kind = obj.type_str()
        if kind in ("w", "r"):
            # Closed ways and relations come back as areas; only open ways stay here.
            if kind == "w" and not obj.is_closed():
                out.skipped["open_way"] += 1
            continue

        tags = dict(obj.tags)
        if kind == "n":
            category = classify(tags)
            if category is not None:
                out.features.append(
                    OsmFeature("n", obj.id, category, tags.get("name"), tags, wkb.create_point(obj))
                )
            continue

        # kind == "a": an assembled area, from a closed way or a relation.
        osm_type = "w" if obj.from_way() else "r"
        try:
            geom = wkb.create_multipolygon(obj)
        except RuntimeError:
            out.skipped["invalid_area"] += 1
            continue
        if osm_type == "r" and is_region_boundary(tags):
            out.boundaries.append(
                OsmBoundary(
                    osm_id=obj.orig_id(),
                    admin_level=tags["admin_level"],
                    name=tags.get("name"),
                    ref=tags.get("ref"),
                    tags=tags,
                    geom_wkb=geom,
                )
            )
            continue
        category = classify(tags)
        if category is not None:
            out.features.append(
                OsmFeature(osm_type, obj.orig_id(), category, tags.get("name"), tags, geom)
            )
    return out
