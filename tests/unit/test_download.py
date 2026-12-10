import hashlib
from datetime import date
from pathlib import Path

import httpx
import pytest

from atlas_ma.ingest.download import download_raw, raw_filename, sha256_file

URL = "https://example.test/morocco-latest.osm.pbf"
SHA_ABC = hashlib.sha256(b"abc").hexdigest()


def client_serving(body: bytes, status: int = 200) -> httpx.Client:
    transport = httpx.MockTransport(lambda _: httpx.Response(status, content=body))
    return httpx.Client(transport=transport)


def fetch(dest: Path, body: bytes, day: date = date(2026, 12, 10), status: int = 200):
    return download_raw(
        URL, dest, "geofabrik-morocco", ".osm.pbf", day, client=client_serving(body, status)
    )


def test_raw_filename_format() -> None:
    name = raw_filename("geofabrik-morocco", date(2026, 12, 10), SHA_ABC, ".osm.pbf")
    assert name == f"geofabrik-morocco_2026-12-10_{SHA_ABC[:12]}.osm.pbf"


@pytest.mark.parametrize(
    ("source", "sha", "suffix"),
    [("Bad_Source", SHA_ABC, ".pbf"), ("ok", "not-a-hash", ".pbf"), ("ok", SHA_ABC, "pbf")],
)
def test_raw_filename_rejects_bad_input(source: str, sha: str, suffix: str) -> None:
    with pytest.raises(ValueError):
        raw_filename(source, date(2026, 12, 10), sha, suffix)


def test_sha256_file(tmp_path: Path) -> None:
    path = tmp_path / "f"
    path.write_bytes(b"abc")
    assert sha256_file(path) == SHA_ABC


def test_first_download_creates_file_and_sidecar(tmp_path: Path) -> None:
    result = fetch(tmp_path, b"abc")

    assert result.created
    assert result.path.name == f"geofabrik-morocco_2026-12-10_{SHA_ABC[:12]}.osm.pbf"
    assert result.path.read_bytes() == b"abc"
    assert (result.size, result.sha256) == (3, SHA_ABC)
    sidecar = result.path.with_name(result.path.name + ".sha256")
    assert sidecar.read_text() == f"{SHA_ABC}  {result.path.name}\n"


def test_same_content_reuses_existing_file(tmp_path: Path) -> None:
    first = fetch(tmp_path, b"abc")
    stat_before = first.path.stat()

    second = fetch(tmp_path, b"abc", day=date(2027, 1, 10))

    assert not second.created
    assert second.path == first.path
    stat_after = first.path.stat()
    assert stat_after.st_ino == stat_before.st_ino
    assert stat_after.st_mtime_ns == stat_before.st_mtime_ns
    assert len(list(tmp_path.glob("*.osm.pbf"))) == 1


def test_new_content_creates_new_file(tmp_path: Path) -> None:
    first = fetch(tmp_path, b"abc")
    second = fetch(tmp_path, b"abcd")

    assert second.created
    assert second.path != first.path
    assert first.path.read_bytes() == b"abc"
    assert len(list(tmp_path.glob("*.osm.pbf"))) == 2


def test_http_error_leaves_no_files(tmp_path: Path) -> None:
    with pytest.raises(httpx.HTTPStatusError):
        fetch(tmp_path, b"oops", status=500)

    assert list(tmp_path.glob("*.osm.pbf")) == []
    assert list((tmp_path / ".tmp").iterdir()) == []
