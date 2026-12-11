import pytest

from atlas_ma.osm.tags import classify, is_region_boundary


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"amenity": "hospital"}, "hospital"),
        ({"healthcare": "hospital"}, "hospital"),
        ({"amenity": "school"}, "school"),
        ({"highway": "bus_stop"}, "bus_stop"),
        ({"public_transport": "platform", "bus": "yes"}, "bus_stop"),
        ({"place": "city"}, "settlement"),
        ({"place": "town"}, "settlement"),
        ({"place": "village"}, "settlement"),
        # Deliberately excluded (ADR 0003)
        ({"amenity": "clinic"}, None),
        ({"amenity": "doctors"}, None),
        ({"healthcare": "clinic"}, None),
        ({"amenity": "kindergarten"}, None),
        ({"amenity": "university"}, None),
        ({"public_transport": "platform"}, None),
        ({"public_transport": "platform", "tram": "yes"}, None),
        ({"place": "hamlet"}, None),
        ({"place": "suburb"}, None),
        ({}, None),
    ],
)
def test_classify(tags: dict[str, str], expected: str | None) -> None:
    assert classify(tags) == expected


def test_classify_hospital_wins_over_other_tags() -> None:
    assert classify({"amenity": "hospital", "highway": "bus_stop"}) == "hospital"


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"boundary": "administrative", "admin_level": "4"}, True),
        ({"boundary": "administrative", "admin_level": "6"}, False),
        ({"boundary": "political", "admin_level": "4"}, False),
        ({"admin_level": "4"}, False),
    ],
)
def test_is_region_boundary(tags: dict[str, str], expected: bool) -> None:
    assert is_region_boundary(tags) is expected
