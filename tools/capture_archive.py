"""Capture original Git metadata and exact tip snapshots from the merged history."""

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

from dummy_history.archive import DUMMY_LINE

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/dummy_history/data"
SOURCES = (
    ("dummy-random-repo", "807f56350f7ab82f1f302fe32654def9c0828b49"),
    ("dummy-random-repo2", "245aead80403743870c1a6db646d2ac7e508fd1f"),
)
FIELDS = (
    "source",
    "sequence",
    "oid",
    "parents",
    "author_timestamp",
    "committer_timestamp",
    "kind",
    "additions",
    "deletions",
    "files_changed",
)


def git(*arguments):
    return subprocess.check_output(["git", "-C", str(ROOT), *arguments])


def classify_subject(subject):
    if re.fullmatch(r"Random commit \d+", subject):
        return "numbered-synthetic"
    if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", subject):
        return "timestamp-synthetic"
    return "repository-setup"


def collect_history(name, tip):
    raw = git(
        "log",
        "--reverse",
        "--topo-order",
        "--no-renames",
        "--numstat",
        "--format=commit%x09%H%x09%P%x09%at%x09%ct%x09%s",
        tip,
        "--",
    ).decode()
    rows = []
    for line in raw.splitlines():
        if line.startswith("commit\t"):
            _, oid, parents, author, committer, subject = line.split("\t", 5)
            rows.append(
                {
                    "source": name,
                    "sequence": len(rows) + 1,
                    "oid": oid,
                    "parents": parents,
                    "author_timestamp": int(author),
                    "committer_timestamp": int(committer),
                    "kind": classify_subject(subject),
                    "additions": 0,
                    "deletions": 0,
                    "files_changed": 0,
                }
            )
        elif line.strip():
            added, deleted, _ = line.split("\t", 2)
            rows[-1]["additions"] += int(added) if added.isdigit() else 0
            rows[-1]["deletions"] += int(deleted) if deleted.isdigit() else 0
            rows[-1]["files_changed"] += 1
    assert rows[-1]["oid"] == tip
    assert len(rows) == int(git("rev-list", "--count", tip))
    return rows


def classify_file(path, payload):
    if path.endswith(".py"):
        return "python-source"
    text = payload.decode("utf-8")
    try:
        json.loads(text)
        return "json"
    except json.JSONDecodeError:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines and all(DUMMY_LINE.fullmatch(line) for line in lines):
            return "dummy-text"
        return "text"


def collect_snapshots(name, tip):
    names = (
        git("ls-tree", "-r", "--name-only", "-z", tip).decode().strip("\0").split("\0")
    )
    snapshots = []
    for filename in names:
        payload = git("show", f"{tip}:{filename}")
        resource = f"originals/{name}/{filename}"
        if filename.endswith(".py"):
            resource += ".txt"
        snapshots.append(
            (
                {
                    "original_path": filename,
                    "resource": resource,
                    "kind": classify_file(filename, payload),
                    "bytes": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                },
                payload,
            )
        )
    return snapshots


def main():
    rows, sources, payloads = [], [], []
    for name, tip in SOURCES:
        source_rows = collect_history(name, tip)
        snapshots = collect_snapshots(name, tip)
        sources.append(
            {
                "name": name,
                "tip": tip,
                "commits": len(source_rows),
                "snapshots": [info for info, _ in snapshots],
            }
        )
        rows.extend(source_rows)
        payloads.extend(snapshots)
    for info, payload in payloads:
        path = DATA / info["resource"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    with (DATA / "commits.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (DATA / "manifest.json").write_text(
        json.dumps({"schema_version": 1, "sources": sources}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Captured {len(rows)} original commits and {len(payloads)} exact file snapshots."
    )


if __name__ == "__main__":
    main()
