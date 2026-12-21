"""Command-line interface for UIIB."""

from __future__ import annotations

import argparse
import json
import sys

from uiib.validate import validate_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(prog="uiib")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="validate a JSONL file")
    validate_parser.add_argument("path")
    args = parser.parse_args()

    if args.command == "validate":
        errors = validate_jsonl(args.path)
        print(json.dumps({"valid": not errors, "error_count": len(errors), "errors": errors}, indent=2))
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
