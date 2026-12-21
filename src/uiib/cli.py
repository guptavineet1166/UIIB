"""Command-line interface for UIIB."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from uiib.validate import validate_jsonl
from uiib.io import iter_source_records, sha256_file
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
    adapt_parser.add_argument("--licence-status", choices=["verified", "unverified", "restricted", "unknown"], default=None)
    adapt_parser.add_argument("--include-source-record", action="store_true", help="include parsed raw records; use only after rights and privacy review")
    adapt_parser.add_argument("--privacy-reviewed", action="store_true", help="confirm privacy review before including raw source records")
    adapt_parser.add_argument("--non-commercial-use-confirmed", action="store_true", help="confirm the intended use complies with a non-commercial source licence")
    adapt_parser.add_argument("--content-rights-reviewed", action="store_true", help="confirm rights in individual WildChat conversation contents were reviewed")
    adapt_parser.add_argument("--manifest", help="UserIntentBench per-task manifest JSON; required for that source")

    args = parser.parse_args()
    if args.command == "validate":
        errors = validate_jsonl(args.path)
        print(json.dumps({"valid": not errors, "error_count": len(errors), "errors": errors}, indent=2))
        sys.exit(1 if errors else 0)

    manifest_index = {}
    manifest_checksum = None
    manifest_path = None
    if args.source == "userintentbench":
        if not args.manifest:
            raise SystemExit("--manifest is required for UserIntentBench; per-task licence must not be guessed")
        manifest_path = Path(args.manifest)
        manifest_checksum = sha256_file(manifest_path)
        manifest_value = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(manifest_value, list):
            manifest_rows = manifest_value
        elif isinstance(manifest_value, dict):
            manifest_rows = manifest_value.get("tasks") or manifest_value.get("items") or manifest_value.get("records")
            if manifest_rows is None:
                manifest_rows = [({"instance_id": key, **value} if isinstance(value, dict) else {}) for key, value in manifest_value.items()]
        else:
            raise SystemExit("manifest must be a JSON object or array")
        for entry in manifest_rows:
            if isinstance(entry, dict):
                entry_id = entry.get("instance_id") or entry.get("id") or entry.get("task_id")
                if entry_id is not None:
                    manifest_index[str(entry_id)] = entry

    if args.source == "intentgrasp" and not args.non_commercial_use_confirmed:
        raise SystemExit("IntentGrasp is CC BY-NC-SA 4.0; pass --non-commercial-use-confirmed only if the intended use complies.")
    if args.source == "wildchat" and not args.content_rights_reviewed:
        raise SystemExit("WildChat ODC-By covers database rights, not necessarily individual contents; review and pass --content-rights-reviewed.")
    if args.include_source_record and (args.licence_status != "verified" or not args.privacy_reviewed):
        raise SystemExit("Raw source inclusion requires --licence-status verified and --privacy-reviewed.")

    adapter = ADAPTERS[args.source]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    source_path = Path(args.input)
    source_checksum = sha256_file(source_path)
    with output.open("w", encoding="utf-8") as stream:
        for source_record in iter_source_records(args.input):
            kwargs = {
                "source_revision": args.revision,
                "source_file_path": source_path.name,
                "source_file_sha256": source_checksum,
                "include_source_record": args.include_source_record,
                "privacy_reviewed": args.privacy_reviewed,
                "non_commercial_use_confirmed": args.non_commercial_use_confirmed,
                "content_rights_reviewed": args.content_rights_reviewed,
            }
            if args.licence_status is not None:
                kwargs["licence_status"] = args.licence_status
            if args.source == "userintentbench":
                task_id = source_record.get("instance_id") or source_record.get("id")
                manifest_entry = manifest_index.get(str(task_id))
                if manifest_entry is None:
                    raise SystemExit(f"no manifest entry for UserIntentBench task {task_id!r}")
                kwargs["manifest_entry"] = manifest_entry
                kwargs["manifest_file_path"] = manifest_path.name
                kwargs["manifest_file_sha256"] = manifest_checksum
            record = adapter(source_record, **kwargs)
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    print(json.dumps({"source": args.source, "records_written": count, "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
