from pathlib import Path

import openpyxl
import pytest

from atlas_ma.stats.hcp import parse_population

TITLE = [("Population légale du Royaume du Maroc",), ()]
HEADER = [
    ("Collectivités territoriales", "المغاربة", "الأجانب", "السكان", "الأسر", "", "الرمز"),
    (None, "Marocains", "Étrangers", "Population", "Ménages", None, "Code géographique"),
]
# A trimmed copy of the real layout: summary blocks, then the province tree with rows that
# must be dropped (cercle, arrondissement, "dont") and a repeated province row.
BODY = [
    ("Ensemble du territoire national", 95, 5, 100, 30, "", None),
    ("Région de Tanger-Tétouan-Al Hoceima", 57, 3, 60, 18, "", 1),
    ("Région de Guelmim-Oued Noun", 38, 2, 40, 12, "", 10),
    ("Ensemble du territoire national (milieu urbain)", 68, 2, 70, 21, "", None),
    ("Région de Tanger-Tétouan-Al Hoceima (milieu urbain)", 49, 1, 50, 15, "", 1),
    ("Région de Guelmim-Oued Noun (milieu urbain)", 19, 1, 20, 6, "", 10),
    ("Préfecture de Tanger-Assilah", 57, 3, 60, 18, "", 1511),
    ("Province de Guelmim", 38, 2, 40, 12, "", 10261),
    ("Préfecture de Tanger-Assilah (milieu urbain)", 49, 1, 50, 15, "", 1511),
    ("Province de Guelmim (milieu urbain)", 19, 1, 20, 6, "", 10261),
    ("Préfecture de Tanger-Assilah", 57, 3, 60, 18, "", 1511),
    ("Commune de Tanger", 47, 3, 50, 15, "", 1511010),
    ("Arrondissement de Mghogha", 20, 1, 21, 6, "", 15110105),
    ("Cercle de Tanger", 10, 0, 10, 3, "", 151105),
    ("Commune de Gueznaia", 10, 0, 10, 3, "", 15110501),
    ("dont le centre urbain de Gueznaia", 5, 0, 5, 1, "", 151105013),
    ("Province de Guelmim", 38, 2, 40, 12, "", 10261),
    ("Commune de Guelmim", 30, 2, 32, 10, "", 102610103),
    ("Commune de Fask*", 8, 0, 8, 2, "", 102610501),
    (),
    ("* Données recueillies auprès de l'Administration locale.", None, None, None, None, "", None),
]


def _xlsx(path: Path, body: list[tuple]) -> Path:
    wb = openpyxl.Workbook()
    for row in TITLE + HEADER + body:
        wb.active.append(row)
    wb.save(path)
    return path


def test_keeps_four_levels_once_each(tmp_path: Path) -> None:
    rows = parse_population(_xlsx(tmp_path / "hcp.xlsx", BODY))

    keys = sorted((r.level, r.milieu, r.hcp_code) for r in rows)
    assert keys == sorted(
        [
            ("national", "total", None),
            ("national", "urbain", None),
            ("region", "total", "1"),
            ("region", "total", "10"),
            ("region", "urbain", "1"),
            ("region", "urbain", "10"),
            ("province", "total", "1511"),
            ("province", "total", "10261"),
            ("province", "urbain", "1511"),
            ("province", "urbain", "10261"),
            ("commune", "total", "1511010"),
            ("commune", "total", "15110501"),
            ("commune", "total", "102610103"),
            ("commune", "total", "102610501"),
        ]
    )


def test_links_codes_to_parents_and_cleans_labels(tmp_path: Path) -> None:
    rows = parse_population(_xlsx(tmp_path / "hcp.xlsx", BODY))
    by_code = {(r.hcp_code, r.milieu): r for r in rows}

    tanger = by_code[("1511", "urbain")]
    assert (tanger.region_code, tanger.province_code) == ("01", "1511")
    assert tanger.label_fr == "Préfecture de Tanger-Assilah"
    assert (tanger.marocains, tanger.etrangers, tanger.population, tanger.menages) == (
        49,
        1,
        50,
        15,
    )

    gueznaia = by_code[("15110501", "total")]
    assert (gueznaia.region_code, gueznaia.province_code) == ("01", "1511")

    fask = by_code[("102610501", "total")]
    assert (fask.region_code, fask.province_code) == ("10", "10261")
    assert fask.label_fr == "Commune de Fask"
    assert fask.local_admin_estimate
    assert not gueznaia.local_admin_estimate

    region = by_code[("10", "total")]
    assert (region.region_code, region.province_code) == ("10", None)


def test_communes_add_up_to_national(tmp_path: Path) -> None:
    rows = parse_population(_xlsx(tmp_path / "hcp.xlsx", BODY))

    national = next(r for r in rows if r.level == "national" and r.milieu == "total")
    assert sum(r.population for r in rows if r.level == "commune") == national.population


def test_rejects_repeat_with_different_figures(tmp_path: Path) -> None:
    body = [*BODY, ("Province de Guelmim", 38, 2, 41, 12, "", 10261)]

    with pytest.raises(ValueError, match="different figures"):
        parse_population(_xlsx(tmp_path / "hcp.xlsx", body))


def test_rejects_unknown_label(tmp_path: Path) -> None:
    body = [*BODY, ("Pachalik de Tanger", 1, 0, 1, 1, "", 15110)]

    with pytest.raises(ValueError, match="unrecognised"):
        parse_population(_xlsx(tmp_path / "hcp.xlsx", body))


def test_rejects_missing_header(tmp_path: Path) -> None:
    path = tmp_path / "hcp.xlsx"
    wb = openpyxl.Workbook()
    for row in BODY:
        wb.active.append(row)
    wb.save(path)

    with pytest.raises(ValueError, match="header row"):
        parse_population(path)
