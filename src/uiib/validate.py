"""Validation helpers for UIIB JSONL records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


def load_schema(schema_path: str | Path | None = None) -> dict[str, Any]:
    path = Path(schema_path) if schema_path else Path(__file__).parents[2] / "schemas" / "uiib-record.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def validate_record(record: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    validator = Draft202012Validator(schema or load_schema())
    return [
        f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(record), key=lambda e: list(map(str, e.absolute_path)))
    ]


def validate_jsonl(path: str | Path, schema: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return line-numbered parse/schema errors; never modify the input file."""
    errors: list[dict[str, Any]] = []
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append({"line": line_number, "error": f"invalid JSON: {exc.msg}"})
            continue
        if not isinstance(record, dict):
            errors.append({"line": line_number, "error": "record must be a JSON object"})
            continue
        for message in validate_record(record, schema):
            errors.append({"line": line_number, "error": message})
    return errors
