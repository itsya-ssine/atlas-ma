from pathlib import Path

import pytest

from atlas_ma.osm.extract import OsmExtract, extract

FIXTURE = Path(__file__).parents[1] / "fixtures" / "osm" / "mini.osm"

# WKB geometry type codes (bytes 1-4, little endian, as written by osmium)
WKB_POINT = 1
WKB_MULTIPOLYGON = 6


def wkb_type(geom_hex: str) -> int:
    raw = bytes.fromhex(geom_hex)
    order = "little" if raw[0] == 1 else "big"
    return int.from_bytes(raw[1:5], order)


@pytest.fixture(scope="module")
def result() -> OsmExtract:
    return extract(FIXTURE)


def test_features_found(result: OsmExtract) -> None:
    found = {(f.osm_type, f.osm_id): f.category for f in result.features}
    assert found == {
        ("n", 1): "hospital",
        ("n", 2): "school",
        ("n", 3): "bus_stop",
        ("n", 4): "settlement",
        ("n", 8): "bus_stop",
        ("w", 100): "hospital",
        ("r", 300): "school",
    }


def test_geometry_types(result: OsmExtract) -> None:
    for f in result.features:
        expected = WKB_POINT if f.osm_type == "n" else WKB_MULTIPOLYGON
        assert wkb_type(f.geom_wkb) == expected, (f.osm_type, f.osm_id)


def test_names_and_tags_kept(result: OsmExtract) -> None:
    town = next(f for f in result.features if f.osm_id == 4)
    assert town.name == "Testville"
    assert town.tags["population"] == "12000"


def test_only_admin_level_4_boundaries(result: OsmExtract) -> None:
    assert len(result.boundaries) == 1
    region = result.boundaries[0]
    assert (region.osm_id, region.admin_level, region.ref) == (200, "4", "99")
    assert region.name == "Region Test"
    assert wkb_type(region.geom_wkb) == WKB_MULTIPOLYGON


def test_open_way_is_skipped(result: OsmExtract) -> None:
    assert result.skipped["open_way"] == 1
    assert ("w", 101) not in {(f.osm_type, f.osm_id) for f in result.features}
