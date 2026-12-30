import json
import subprocess
from pathlib import Path

import pytest

from dummy_history import (
    list_sources,
    load_dummy_rows,
    load_history,
    load_manifest,
    read_snapshot,
    summarize_history,
    verify_archive,
)

ROOT = Path(__file__).resolve().parents[1]
FIRST = "dummy-random-repo"
SECOND = "dummy-random-repo2"


def git(*arguments):
    return subprocess.check_output(["git", "-C", str(ROOT), *arguments])


def test_complete_archive():
    assert list_sources() == (FIRST, SECOND)
    assert verify_archive() == {
        "commits": 3676,
        "unique_commits": 3676,
        "snapshots": 6,
        "snapshot_bytes": 17513,
    }
    assert len(load_history(FIRST)) == 447
    assert len(load_history(SECOND)) == 3229


def test_every_original_commit_and_snapshot_matches_git():
    for source in load_manifest()["sources"]:
        name, tip = source["name"], source["tip"]
        records = load_history(name)
        actual = (
            git(
                "log",
                "--reverse",
                "--topo-order",
                "--format=%H%x09%P%x09%at%x09%ct",
                tip,
                "--",
            )
            .decode()
            .splitlines()
        )
        expected = [
            f"{record.oid}\t{' '.join(record.parents)}\t{int(record.authored_at.timestamp())}\t{int(record.committed_at.timestamp())}"
            for record in records
        ]
        assert actual == expected
        for snapshot in source["snapshots"]:
            filename = snapshot["original_path"]
            assert read_snapshot(name, filename) == git("show", f"{tip}:{filename}")


def test_normalized_legacy_data():
    assert len(load_dummy_rows(FIRST, "dummy.txt")) == 310
    assert len(load_dummy_rows(FIRST, "dummy1.txt")) == 48
    rows = load_dummy_rows(FIRST, "data.json")
    assert len(rows) == 100
    assert rows[0].commit_index == 0 and rows[0].line_number == 2
    assert {row.value for row in rows} == {1, 2}
    assert "date" in json.loads(read_snapshot(SECOND, "data.json"))
    with pytest.raises(ValueError):
        load_dummy_rows(SECOND, "data.json")


def test_summary_uses_actual_dates_and_numstat():
    summary = summarize_history(load_history(SECOND))
    assert summary["commits"] == 3229
    assert summary["committer_year_counts"] == {2023: 3229}
    assert summary["author_committer_mismatches"] == 3223
    assert summary["lines_added"] == 3279
    assert summary["lines_deleted"] == 3227
    assert summarize_history([])["commits"] == 0


def test_unknown_source_and_file_are_rejected():
    with pytest.raises(ValueError):
        load_history("unknown")
    with pytest.raises(ValueError):
        read_snapshot(FIRST, "../manifest.json")
