"""Command-line interface for UIIB."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from uiib.validate import validate_jsonl
from uiib.io import iter_source_records
from uiib.adapters import (
    adapt_thoughttrace, adapt_wildchat, adapt_intentgrasp, adapt_userintentbench,
)

ADAPTERS = {
    "thoughttrace": adapt_thoughttrace,
    "wildchat": adapt_wildchat,
    "intentgrasp": adapt_intentgrasp,
    "userintentbench": adapt_userintentbench,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="uiib")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="validate a UIIB JSONL file")
    validate_parser.add_argument("path")

    adapt_parser = subparsers.add_parser("adapt", help="adapt a source file to UIIB JSONL")
    adapt_parser.add_argument("source", choices=sorted(ADAPTERS))
    adapt_parser.add_argument("input")
    adapt_parser.add_argument("--output", required=True)
    adapt_parser.add_argument("--revision", required=True, help="immutable source commit/tag/dataset revision")
    adapt_parser.add_argument("--licence")
    adapt_parser.add_argument("--licence-evidence-uri")
    adapt_parser.add_argument("--licence-status", choices=["verified", "unverified", "restricted", "unknown"], default="unknown")
    adapt_parser.add_argument("--include-source-record", action="store_true", help="include parsed raw records; use only after rights and privacy review")

    args = parser.parse_args()
    if args.command == "validate":
        errors = validate_jsonl(args.path)
        print(json.dumps({"valid": not errors, "error_count": len(errors), "errors": errors}, indent=2))
        sys.exit(1 if errors else 0)

    adapter = ADAPTERS[args.source]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open("w", encoding="utf-8") as stream:
        for source_record in iter_source_records(args.input):
            kwargs = {
                "source_revision": args.revision,
                "licence_identifier": args.licence,
                "licence_evidence_uri": args.licence_evidence_uri,
                "licence_status": args.licence_status,
                "include_source_record": args.include_source_record,
            }
            if args.source == "userintentbench":
                raise SystemExit(
                    "UserIntentBench CLI ingestion requires per-task manifest joins. "
                    "Use adapt_userintentbench(record, manifest_entry=...) in Python; "
                    "the CLI will not guess per-task licences."
                )
            record = adapter(source_record, **kwargs)
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    print(json.dumps({"source": args.source, "records_written": count, "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
