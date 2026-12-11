"""Which OSM tags count as which facility category. Pure functions, no I/O.

Definitions and their rationale are recorded in docs/decisions/0003-osm-facility-definitions.md.
"""

from collections.abc import Mapping

HOSPITAL = "hospital"
SCHOOL = "school"
BUS_STOP = "bus_stop"
SETTLEMENT = "settlement"
CATEGORIES = (HOSPITAL, SCHOOL, BUS_STOP, SETTLEMENT)

SETTLEMENT_PLACES = ("city", "town", "village")

# (key, value) pairs that can make an object relevant: used as the pyosmium pre-filter,
# so that only these objects reach Python and get assembled into areas.
RELEVANT_TAGS: tuple[tuple[str, str], ...] = (
    ("amenity", "hospital"),
    ("healthcare", "hospital"),
    ("amenity", "school"),
    ("highway", "bus_stop"),
    ("public_transport", "platform"),
    *(("place", p) for p in SETTLEMENT_PLACES),
    ("admin_level", "4"),
)


def classify(tags: Mapping[str, str]) -> str | None:
    """Return the facility category of an object's tags, or None if it is not one we track."""
    if tags.get("amenity") == "hospital" or tags.get("healthcare") == "hospital":
        return HOSPITAL
    if tags.get("amenity") == "school":
        return SCHOOL
    if tags.get("highway") == "bus_stop" or (
        tags.get("public_transport") == "platform" and tags.get("bus") == "yes"
    ):
        return BUS_STOP
    if tags.get("place") in SETTLEMENT_PLACES:
        return SETTLEMENT
    return None


def is_region_boundary(tags: Mapping[str, str]) -> bool:
    """True for a first-level administrative boundary (Morocco's regions are admin_level=4)."""
    return tags.get("boundary") == "administrative" and tags.get("admin_level") == "4"
