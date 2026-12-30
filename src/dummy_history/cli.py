"""Explore and verify the original synthetic history archives."""

import argparse
import json
from dataclasses import asdict

from .archive import (
    list_sources,
    load_dummy_rows,
    load_history,
    load_manifest,
    summarize_history,
    verify_archive,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify", help="Check source histories and snapshot hashes")
    commands.add_parser(
        "manifest", help="Show the original source tips and snapshot manifest"
    )
    summary = commands.add_parser(
        "summary", help="Summarize original timestamps and file changes"
    )
    summary.add_argument("--source", choices=list_sources())
    rows = commands.add_parser("rows", help="Read normalized dummy-text records")
    rows.add_argument("source", choices=list_sources())
    rows.add_argument("filename")
    rows.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            result = verify_archive()
        elif args.command == "manifest":
            result = load_manifest()
        elif args.command == "summary":
            result = summarize_history(load_history(args.source))
        else:
            if args.limit < 0:
                raise ValueError("limit must be nonnegative")
            result = [
                asdict(row)
                for row in load_dummy_rows(args.source, args.filename)[: args.limit]
            ]
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
