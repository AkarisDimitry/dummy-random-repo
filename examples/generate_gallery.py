"""Visualize the archived Git commit metadata and normalized original text rows."""

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from dummy_history import (
    list_sources,
    load_dummy_rows,
    load_history,
    summarize_history,
    verify_archive,
)

matplotlib.use("Agg")

BACKGROUND = "#182538"
PANEL = "#24354b"
TEXT = "#e8eff9"
MUTED = "#a9bbd0"
COLORS = ["#9bd3e9", "#c3afe9"]
ROW_COLORS = ["#a9e5cd", "#f4bcd7"]
SOURCE_LABELS = ("dummy-random-repo", "dummy-random-repo2")


def style():
    plt.rcParams.update(
        {
            "figure.facecolor": BACKGROUND,
            "axes.facecolor": PANEL,
            "axes.edgecolor": "#536a83",
            "axes.labelcolor": TEXT,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": TEXT,
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.axisbelow": True,
            "axes.grid": True,
            "grid.color": "#52647b",
            "grid.alpha": 0.24,
        }
    )


def count_panel(axis, groups, maximum):
    totals = [len(records) for records in groups]
    bars = axis.barh([0, 1], totals, color=COLORS, height=0.48)
    axis.bar_label(
        bars,
        labels=[f"{total:,}" for total in totals],
        padding=5,
        fontsize=12,
        color=TEXT,
    )
    axis.set(
        yticks=[0, 1],
        yticklabels=SOURCE_LABELS,
        xlim=(0, maximum * 1.19),
        xlabel="Original commits",
        title="Two preserved source histories",
    )
    axis.invert_yaxis()


def annual_panel(axis, groups, years, maximum):
    positions = np.arange(len(years))
    for index, (records, color, label) in enumerate(
        zip(groups, COLORS, SOURCE_LABELS, strict=True)
    ):
        counts = Counter(record.authored_at.year for record in records)
        axis.bar(
            positions + (index - 0.5) * 0.4,
            [counts[year] for year in years],
            width=0.38,
            color=color,
            label=label,
        )
    axis.set(
        xticks=positions,
        xticklabels=years,
        ylim=(0, maximum * 1.12),
        title="Author-date distribution",
        ylabel="Original commits",
    )
    axis.legend(
        loc="upper left", facecolor=PANEL, edgecolor="none", labelcolor=TEXT, fontsize=8
    )


def timestamp_panel(axis, groups, date_range):
    for records, color, label in zip(groups, COLORS, SOURCE_LABELS, strict=True):
        axis.scatter(
            [record.authored_at for record in records],
            [record.committed_at for record in records],
            s=11,
            alpha=0.35,
            color=color,
            label=label,
            linewidths=0,
        )
    axis.plot(
        date_range,
        date_range,
        color="#96a9c2",
        linestyle="--",
        linewidth=1,
        label="Equal timestamps",
    )
    axis.set(
        xlim=date_range,
        ylim=date_range,
        xlabel="Author date (UTC)",
        ylabel="Committer date (UTC)",
        title="Two different Git timestamps",
    )
    axis.xaxis.set_major_locator(mdates.YearLocator(2))
    axis.yaxis.set_major_locator(mdates.YearLocator(2))
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axis.yaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axis.legend(
        loc="lower right",
        facecolor=PANEL,
        edgecolor="none",
        labelcolor=TEXT,
        fontsize=8,
    )


def changes_panel(axis, groups, maximum, line_maximum):
    for records, color, label in zip(groups, COLORS, SOURCE_LABELS, strict=True):
        progress = np.arange(1, len(records) + 1)
        additions = np.cumsum([record.additions for record in records])
        deletions = np.cumsum([record.deletions for record in records])
        axis.plot(
            progress, additions, color=color, linewidth=2.25, label=f"{label} added"
        )
        axis.plot(
            progress,
            deletions,
            color=color,
            linewidth=1.5,
            linestyle="--",
            label=f"{label} removed",
        )
    axis.set(
        xlim=(0, maximum * 1.02),
        ylim=(0, line_maximum * 1.06),
        xlabel="Original graph-order sequence",
        ylabel="Cumulative lines",
        title="Measured file changes",
    )
    axis.legend(
        loc="upper left",
        facecolor=PANEL,
        edgecolor="none",
        labelcolor=TEXT,
        fontsize=7.5,
    )


def offsets_panel(axis, groups):
    values = [
        np.array(
            [
                (record.committed_at - record.authored_at).total_seconds() / 86400
                for record in records
            ]
        )
        for records in groups
    ]
    limits = (
        min(group.min() for group in values),
        max(group.max() for group in values),
    )
    bins = np.linspace(limits[0] - 1, limits[1] + 1, 44)
    for group, color, label in zip(values, COLORS, SOURCE_LABELS, strict=True):
        axis.hist(
            group, bins=bins, alpha=0.8, color=color, label=label, edgecolor=PANEL
        )
    axis.axvline(0, linestyle="--", color=TEXT, linewidth=1)
    axis.set(
        xlabel="Committer minus author date (days)",
        ylabel="Original commits",
        title="Timestamp offsets in synthetic histories",
    )
    axis.legend(
        loc="upper right",
        facecolor=PANEL,
        edgecolor="none",
        labelcolor=TEXT,
        fontsize=8,
    )


def rows_panel(axis, normalized):
    names = list(normalized)
    positions = np.arange(len(names))
    bottom = np.zeros(len(names), dtype=int)
    for index, value in enumerate((1, 2)):
        counts = [sum(row.value == value for row in normalized[name]) for name in names]
        axis.bar(
            positions,
            counts,
            bottom=bottom,
            color=ROW_COLORS[index],
            width=0.65,
            label=f"Value {value}",
        )
        bottom += counts
    for position, total in enumerate(bottom):
        axis.text(position, total + 4, str(total), ha="center", color=TEXT, fontsize=12)
    axis.set(
        xticks=positions,
        xticklabels=names,
        ylim=(0, max(bottom) * 1.18),
        ylabel="Original rows",
        title="Normalized legacy text records",
    )
    axis.legend(
        loc="upper right",
        facecolor=PANEL,
        edgecolor="none",
        labelcolor=TEXT,
        fontsize=9,
    )


def generate(output):
    verified = verify_archive()
    groups = [load_history(source) for source in list_sources()]
    all_records = load_history()
    years = list(
        range(
            min(r.authored_at.year for r in all_records),
            max(r.authored_at.year for r in all_records) + 1,
        )
    )
    annual_max = max(
        max(Counter(record.authored_at.year for record in records).values())
        for records in groups
    )
    date_range = [
        np.datetime64(f"{years[0]}-01-01"),
        np.datetime64(f"{years[-1] + 1}-01-01"),
    ]
    max_count = max(map(len, groups))
    max_lines = max(
        max(
            sum(record.additions for record in records),
            sum(record.deletions for record in records),
        )
        for records in groups
    )
    normalized = {
        name: load_dummy_rows(SOURCE_LABELS[0], name)
        for name in ("data.json", "dummy.txt", "dummy1.txt")
    }
    summary = {
        "archive": verified,
        "sources": {
            name: summarize_history(records)
            for name, records in zip(SOURCE_LABELS, groups, strict=True)
        },
        "legacy_rows": {
            name: {
                "rows": len(rows),
                "values": dict(Counter(row.value for row in rows)),
            }
            for name, rows in normalized.items()
        },
    }
    (output / "archive_summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(2, 3, figsize=(16, 9), layout="constrained")
    fig.suptitle(
        f"Unified historical synthetic dataset | {verified['commits']:,} original commits · {verified['snapshots']} exact file snapshots",
        fontsize=21,
        color=TEXT,
        fontweight="bold",
    )
    count_panel(axes[0, 0], groups, max_count)
    annual_panel(axes[0, 1], groups, years, annual_max)
    timestamp_panel(axes[0, 2], groups, date_range)
    offsets_panel(axes[1, 0], groups)
    changes_panel(axes[1, 1], groups, max_count, max_lines)
    rows_panel(axes[1, 2], normalized)
    fig.savefig(output / "archive_dashboard.png", dpi=110)
    plt.close(fig)

    frames = []
    for fraction in np.linspace(0.03, 1, 32):
        partial = [
            records[: max(1, round(len(records) * fraction))] for records in groups
        ]
        count = sum(map(len, partial))
        fig, axes = plt.subplots(2, 2, figsize=(11, 7), dpi=90, layout="constrained")
        fig.suptitle(
            f"Reading the original history | {count:,}/{verified['commits']:,} commits",
            fontsize=19,
            color=TEXT,
            fontweight="bold",
        )
        count_panel(axes[0, 0], partial, max_count)
        annual_panel(axes[0, 1], partial, years, annual_max)
        timestamp_panel(axes[1, 0], partial, date_range)
        changes_panel(axes[1, 1], partial, max_count, max_lines)
        fig.canvas.draw()
        frames.append(
            Image.fromarray(np.asarray(fig.canvas.buffer_rgba()).copy())
            .convert("RGB")
            .quantize(colors=160)
        )
        plt.close(fig)
    frames[0].save(
        output / "archive_history.gif",
        save_all=True,
        append_images=frames[1:],
        duration=150,
        loop=0,
        optimize=True,
    )
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).parent / "results"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    style()
    generate(args.output)


if __name__ == "__main__":
    main()
