"""Read and validate the original historical commit and file snapshots."""

import csv
import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from importlib.resources import files

DATA = files("dummy_history").joinpath("data")
DUMMY_LINE = re.compile(r"Dummy content for commit (\d+)\s+(\d+)")


@dataclass(frozen=True)
class CommitRecord:
    """One original Git commit, with timestamps and Git numstat measurements."""

    source: str
    sequence: int
    oid: str
    parents: tuple[str, ...]
    authored_at: datetime
    committed_at: datetime
    kind: str
    additions: int
    deletions: int
    files_changed: int


@dataclass(frozen=True)
class DummyRow:
    """Original synthetic row, preserving its line number and repeated IDs."""

    line_number: int
    commit_index: int
    value: int


def load_manifest() -> dict:
    """Return source tips, commit counts and exact original snapshot checksums."""
    return json.loads(DATA.joinpath("manifest.json").read_text(encoding="utf-8"))


def list_sources() -> tuple[str, ...]:
    """List the two original source histories."""
    return tuple(source["name"] for source in load_manifest()["sources"])


def _source(source: str) -> dict:
    for entry in load_manifest()["sources"]:
        if entry["name"] == source:
            return entry
    raise ValueError(f"Unknown source: {source}")


def _snapshot(source: str, filename: str) -> dict:
    for snapshot in _source(source)["snapshots"]:
        if snapshot["original_path"] == filename:
            return snapshot
    raise ValueError(f"Unknown original file: {source}/{filename}")


@lru_cache(maxsize=1)
def _all_records() -> tuple[CommitRecord, ...]:
    with DATA.joinpath("commits.csv").open("r", encoding="utf-8", newline="") as handle:
        return tuple(
            CommitRecord(
                source=row["source"],
                sequence=int(row["sequence"]),
                oid=row["oid"],
                parents=tuple(row["parents"].split()),
                authored_at=datetime.fromtimestamp(
                    int(row["author_timestamp"]), timezone.utc
                ),
                committed_at=datetime.fromtimestamp(
                    int(row["committer_timestamp"]), timezone.utc
                ),
                kind=row["kind"],
                additions=int(row["additions"]),
                deletions=int(row["deletions"]),
                files_changed=int(row["files_changed"]),
            )
            for row in csv.DictReader(handle)
        )


def load_history(source: str | None = None) -> tuple[CommitRecord, ...]:
    """Return immutable records in each source's parent-before-child order.

    Three source kinds distinguish numbered synthetic commits, timestamp-named
    synthetic commits and repository setup commits. Both date types use UTC.
    The combined sequence preserves the manifest's source order.
    """
    history = _all_records()
    if source is None:
        return history
    _source(source)
    return tuple(record for record in history if record.source == source)


def read_snapshot(source: str, filename: str) -> bytes:
    """Return the exact bytes of a file at an original source tip.

    Historical scripts are stored as text resources. The filename argument is
    the original repository-relative name, as recorded in the manifest.
    """
    snapshot = _snapshot(source, filename)
    return DATA.joinpath(*snapshot["resource"].split("/")).read_bytes()


def load_dummy_rows(source: str, filename: str) -> tuple[DummyRow, ...]:
    """Parse legacy dummy-text files, including the original misnamed data.json."""
    snapshot = _snapshot(source, filename)
    if snapshot["kind"] != "dummy-text":
        raise ValueError(f"{source}/{filename} is not a dummy-text dataset")
    rows = []
    for line_number, line in enumerate(
        read_snapshot(source, filename).decode().splitlines(), 1
    ):
        if not line.strip():
            continue
        match = DUMMY_LINE.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Unexpected row at line {line_number}")
        rows.append(DummyRow(line_number, int(match.group(1)), int(match.group(2))))
    return tuple(rows)


def summarize_history(records: Iterable[CommitRecord]) -> dict:
    """Aggregate real archived dates, commit kinds, and line-change counts."""
    records = tuple(records)
    author_dates = [record.authored_at for record in records]
    committer_dates = [record.committed_at for record in records]
    return {
        "commits": len(records),
        "author_year_counts": dict(
            sorted(Counter(date.year for date in author_dates).items())
        ),
        "committer_year_counts": dict(
            sorted(Counter(date.year for date in committer_dates).items())
        ),
        "first_author_date": min(author_dates).isoformat() if author_dates else None,
        "last_author_date": max(author_dates).isoformat() if author_dates else None,
        "author_committer_mismatches": sum(
            record.authored_at != record.committed_at for record in records
        ),
        "kinds": dict(sorted(Counter(record.kind for record in records).items())),
        "lines_added": sum(record.additions for record in records),
        "lines_deleted": sum(record.deletions for record in records),
    }


def verify_archive() -> dict:
    """Check original source lengths, graph connectivity and every file checksum.

    Raises ``ValueError`` if the packaged archive is incomplete or inconsistent.
    Returns counts of the validated commits, files, and original bytes.
    """
    manifest = load_manifest()
    all_records = load_history()
    total_commits = total_files = total_bytes = 0
    unique_oids = set()
    for source in manifest["sources"]:
        name = source["name"]
        records = load_history(name)
        if (
            len(records) != source["commits"]
            or not records
            or records[-1].oid != source["tip"]
        ):
            raise ValueError(f"Incomplete history for {name}")
        seen = set()
        for sequence, record in enumerate(records, 1):
            if (
                record.sequence != sequence
                or record.oid in seen
                or any(parent not in seen for parent in record.parents)
            ):
                raise ValueError(f"Invalid graph order for {name}")
            if not re.fullmatch(r"[0-9a-f]{40}", record.oid):
                raise ValueError(f"Invalid commit ID for {name}")
            seen.add(record.oid)
        unique_oids.update(seen)
        total_commits += len(records)
        for snapshot in source["snapshots"]:
            payload = read_snapshot(name, snapshot["original_path"])
            if (
                len(payload) != snapshot["bytes"]
                or hashlib.sha256(payload).hexdigest() != snapshot["sha256"]
            ):
                raise ValueError(
                    f"Snapshot mismatch for {name}/{snapshot['original_path']}"
                )
            if snapshot["kind"] == "dummy-text":
                load_dummy_rows(name, snapshot["original_path"])
            total_files += 1
            total_bytes += len(payload)
    if total_commits != len(all_records):
        raise ValueError("Unrecognized records in the unified dataset")
    return {
        "commits": total_commits,
        "unique_commits": len(unique_oids),
        "snapshots": total_files,
        "snapshot_bytes": total_bytes,
    }
