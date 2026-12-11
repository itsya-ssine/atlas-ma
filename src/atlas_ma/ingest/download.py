"""Download source files into data/raw/ as immutable, checksummed files.

A raw file is named ``{source}_{YYYY-MM-DD}_{sha256[:12]}{suffix}`` and gets a
``.sha256`` sidecar in ``sha256sum`` format. Existing files are never overwritten:
if a file with the same source and checksum already exists, it is reused.
"""

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx

SHORT_HASH_LEN = 12
CHUNK_SIZE = 1024 * 1024
_SOURCE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


@dataclass(frozen=True)
class RawFile:
    path: Path
    sha256: str
    size: int
    created: bool


def raw_filename(source: str, retrieved: date, sha256: str, suffix: str) -> str:
    """Build the raw filename, e.g. ``geofabrik-morocco_2026-12-10_3fa9c1d2e4b5.osm.pbf``."""
    if not _SOURCE_RE.match(source):
        raise ValueError(f"source must be lowercase kebab-case, got {source!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError(f"not a sha256 hex digest: {sha256!r}")
    if not suffix.startswith("."):
        raise ValueError(f"suffix must start with '.', got {suffix!r}")
    return f"{source}_{retrieved.isoformat()}_{sha256[:SHORT_HASH_LEN]}{suffix}"


def sha256_file(path: Path) -> str:
    """Return the hex sha256 digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def _find_existing(dest_dir: Path, source: str, sha256: str, suffix: str) -> Path | None:
    pattern = f"{source}_*_{sha256[:SHORT_HASH_LEN]}{suffix}"
    for candidate in sorted(dest_dir.glob(pattern)):
        if sha256_file(candidate) == sha256:
            return candidate
    return None


def latest_raw(dest_dir: Path, source: str, suffix: str) -> RawFile:
    """Return the newest raw file of ``source`` in ``dest_dir``, by the date in its name.

    Two files with the same date (content changed within a day) are ordered by
    modification time. The checksum comes from the ``.sha256`` sidecar, which must agree
    with the short hash in the file name; the file itself is not re-hashed.
    """
    pattern = re.compile(
        rf"^{re.escape(source)}_(\d{{4}}-\d{{2}}-\d{{2}})_([0-9a-f]{{{SHORT_HASH_LEN}}})"
        rf"{re.escape(suffix)}$"
    )
    candidates = [
        (date.fromisoformat(m[1]), path.stat().st_mtime_ns, path)
        for path in dest_dir.glob(f"{source}_*{suffix}")
        if (m := pattern.match(path.name))
    ]
    if not candidates:
        raise FileNotFoundError(f"no raw file for {source!r} ({suffix}) in {dest_dir}")
    path = max(candidates)[2]

    sidecar = path.with_name(path.name + ".sha256")
    sha256 = sidecar.read_text().split()[0]
    if not path.name.endswith(f"_{sha256[:SHORT_HASH_LEN]}{suffix}"):
        raise ValueError(f"{sidecar.name} does not match the hash in {path.name}")
    return RawFile(path=path, sha256=sha256, size=path.stat().st_size, created=False)


def download_raw(
    url: str,
    dest_dir: Path,
    source: str,
    suffix: str,
    retrieved: date,
    client: httpx.Client | None = None,
) -> RawFile:
    """Download ``url`` into ``dest_dir`` without ever overwriting an existing file.

    The body is streamed to a temporary file while hashed. If a file with the same
    source and content already exists, the temporary file is discarded and the
    existing file is returned with ``created=False``.
    """
    tmp_dir = dest_dir / ".tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{uuid.uuid4().hex}.part"

    owns_client = client is None
    http = client or httpx.Client(follow_redirects=True, timeout=httpx.Timeout(30.0, read=300.0))
    digest = hashlib.sha256()
    size = 0
    try:
        with http.stream("GET", url) as response, tmp_path.open("wb") as f:
            response.raise_for_status()
            for chunk in response.iter_bytes(CHUNK_SIZE):
                f.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        sha256 = digest.hexdigest()

        existing = _find_existing(dest_dir, source, sha256, suffix)
        if existing is not None:
            return RawFile(path=existing, sha256=sha256, size=size, created=False)

        final_path = dest_dir / raw_filename(source, retrieved, sha256, suffix)
        # os.link fails with FileExistsError instead of replacing the target.
        os.link(tmp_path, final_path)
        sidecar = final_path.with_name(final_path.name + ".sha256")
        with sidecar.open("x") as f:
            f.write(f"{sha256}  {final_path.name}\n")
        return RawFile(path=final_path, sha256=sha256, size=size, created=True)
    finally:
        tmp_path.unlink(missing_ok=True)
        if owns_client:
            http.close()
