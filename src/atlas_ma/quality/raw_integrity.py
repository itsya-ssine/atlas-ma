"""Check that the raw files in data/raw/ are still what was downloaded.

Raw files are immutable (atlas_ma.ingest.download): each one is named after its checksum
and has a ``.sha256`` sidecar written when it was stored. This module re-hashes every file
and reports anything that no longer agrees. It only reads; it never repairs a file.
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from atlas_ma.ingest.download import parse_raw_filename, sha256_file

SIDECAR_SUFFIX = ".sha256"
# sha256sum format: "<hex digest>  <file name>"
_SIDECAR_RE = re.compile(r"^(?P<sha256>[0-9a-f]{64}) [ *](?P<name>\S.*)$")


class IssueKind(StrEnum):
    BAD_NAME = "bad_name"
    MISSING_SIDECAR = "missing_sidecar"
    ORPHAN_SIDECAR = "orphan_sidecar"
    BAD_SIDECAR = "bad_sidecar"
    NAME_MISMATCH = "name_mismatch"
    DIGEST_MISMATCH = "digest_mismatch"


@dataclass(frozen=True)
class RawIssue:
    file: str
    kind: IssueKind
    detail: str


def _read_sidecar(sidecar: Path) -> tuple[str, str] | None:
    """Return (sha256, file name) from a sidecar, or None if it is malformed."""
    m = _SIDECAR_RE.match(sidecar.read_text().strip())
    return (m["sha256"], m["name"]) if m else None


def _check_file(path: Path) -> list[RawIssue]:
    name = path.name
    parsed = parse_raw_filename(name)
    if parsed is None:
        return [RawIssue(name, IssueKind.BAD_NAME, "not {source}_{YYYY-MM-DD}_{hash}{suffix}")]

    sidecar = path.with_name(name + SIDECAR_SUFFIX)
    if not sidecar.is_file():
        return [RawIssue(name, IssueKind.MISSING_SIDECAR, f"no {sidecar.name}")]
    content = _read_sidecar(sidecar)
    if content is None or content[1] != name:
        return [RawIssue(name, IssueKind.BAD_SIDECAR, f"{sidecar.name} is not '<sha256>  {name}'")]

    recorded = content[0]
    issues = []
    if not recorded.startswith(parsed.short_hash):
        issues.append(
            RawIssue(name, IssueKind.NAME_MISMATCH, f"sidecar digest {recorded[:12]}… ≠ name")
        )
    actual = sha256_file(path)
    if actual != recorded:
        issues.append(
            RawIssue(
                name,
                IssueKind.DIGEST_MISMATCH,
                f"content {actual[:12]}… ≠ sidecar {recorded[:12]}…",
            )
        )
    return issues


def raw_dir_files(raw_dir: Path) -> list[Path]:
    """Files ``verify_raw_dir`` checks: data files and sidecars, sorted by name.

    Hidden entries (``.tmp/``, ``.gitkeep``) and subdirectories are skipped.
    """
    return sorted(p for p in raw_dir.iterdir() if p.is_file() and not p.name.startswith("."))


def verify_raw_dir(raw_dir: Path) -> list[RawIssue]:
    """Re-hash every raw file in ``raw_dir`` and return the issues found (empty if none)."""
    issues = []
    for path in raw_dir_files(raw_dir):
        if path.name.endswith(SIDECAR_SUFFIX):
            data_file = path.with_name(path.name.removesuffix(SIDECAR_SUFFIX))
            if not data_file.is_file():
                issues.append(RawIssue(path.name, IssueKind.ORPHAN_SIDECAR, "no data file"))
        else:
            issues.extend(_check_file(path))
    return issues
