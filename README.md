# Unified Dummy Git History | Historical fixture archive

[![Tests](https://github.com/AkarisDimitry/dummy-random-repo/actions/workflows/tests.yml/badge.svg)](https://github.com/AkarisDimitry/dummy-random-repo/actions/workflows/tests.yml)
[![Documentation](https://github.com/AkarisDimitry/dummy-random-repo/actions/workflows/pages.yml/badge.svg)](https://akarisdimitry.github.io/dummy-random-repo/)

A unified, reproducible archive of two original synthetic Git history experiments.
Inspect **3,676 original commits** and six byte-for-byte source-tip file snapshots
through a small Python API and CLI. The data is useful for testing history
parsers, chronological analysis, graph traversal and legacy data import.

[Documentation](https://akarisdimitry.github.io/dummy-random-repo/) · [Animated gallery](https://akarisdimitry.github.io/dummy-random-repo/gallery.html)

![Animated reconstruction from original commit metadata](examples/results/archive_history.gif)

## Unified source histories

| Original repository | Original tip | Commits | Snapshots |
| --- | --- | ---: | ---: |
| `dummy-random-repo` | `807f563` | 447 | 4 |
| `dummy-random-repo2` | `245aead` | 3,229 | 2 |
| Total unique commits | | 3,676 | 6 |

Both original commit graphs are retained in the unified Git history. The
packaged archive preserves the full parent relationships, commit IDs, author
and committer timestamps, and Git line-change measurements. The six file
snapshots retain all 17,513 original bytes. Each snapshot is checked against
its original Git object and recorded SHA-256 checksum.

The data comes from historical synthetic experiments. In the second source,
author dates span 2016–2023, and 3,223 author/committer timestamps differ.
The distinction is useful for testing chronological tools.

## Installation

```bash
pip install git+https://github.com/AkarisDimitry/dummy-random-repo.git
```

The inspection API requires Python 3.10+ with no third-party runtime dependencies.
After installation, the committed archive can be read without access to Git.

## Quickstart

```bash
dummy-history verify
dummy-history summary --source dummy-random-repo2
dummy-history rows dummy-random-repo data.json --limit 5
dummy-history manifest
```

The original `data.json` in the first source contains 100 synthetic text rows.
The normalized API parses these records and retains their original line numbers.
The second source also includes a valid JSON timestamp snapshot.

## Python API

```python
from dummy_history import (
    load_history, load_dummy_rows, summarize_history, verify_archive,
)

history = load_history("dummy-random-repo2")
print(summarize_history(history))
rows = load_dummy_rows("dummy-random-repo", "dummy.txt")
print(rows[0])
print(verify_archive())
```

| Function | Purpose |
| --- | --- |
| `list_sources()` | List the original source histories |
| `load_manifest()` | Read source revisions and snapshot checksums |
| `load_history(source=None)` | Load immutable original commit records |
| `summarize_history(records)` | Aggregate actual timestamps and file changes |
| `read_snapshot(source, filename)` | Retrieve exact original file bytes |
| `load_dummy_rows(source, filename)` | Normalize historical plain-text rows |
| `verify_archive()` | Validate original counts, graph order and all snapshots |

`CommitRecord` includes an object ID, parent object IDs, source-local sequence,
UTC timestamps, commit kind, additions, deletions and changed-file count.

## Reproduce the archive and graphics

![Original source statistics and normalized records](examples/results/archive_dashboard.png)

The [summary data](examples/results/archive_summary.json) and charts are
computed from the committed original Git metadata. The animation reveals the
actual source histories in graph order.

```bash
pip install -e ".[dev,docs,examples]"
python tools/capture_archive.py
python examples/generate_gallery.py
pytest
sphinx-build -W -b html docs/source docs/_build/html
```

Recreating the archive and running the Git-object comparison tests require a
full checkout containing both original tip commits. The extraction reads Git
history in a batch per source and captures only the original tip snapshots.

## Project structure

- `src/dummy_history/`: read-only archive API, CLI and packaged data.
- `src/dummy_history/data/`: original commit metadata, checksum manifest and exact source file snapshots; the historical scripts are stored as text resources.
- `tools/capture_archive.py`: regenerate the archive from the two original revisions.
- `tests/`: compare every captured commit and file with the original Git objects.
- `examples/`: visualizations and machine-readable summaries.
- `docs/`: Sphinx user guide, API reference and examples.

For generating new synthetic test repositories, see the companion
[Random Repo fixture generator](https://github.com/AkarisDimitry/random-repo).
