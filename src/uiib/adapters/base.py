"""Shared, loss-accounted adapter primitives. Never mutate source records."""
from __future__ import annotations

import base64
import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from copy import deepcopy
from typing import Any, Iterable


ADAPTER_VERSION = "0.1.0"


def json_safe(value: Any) -> Any:
    """Convert Arrow and Python scalar values to JSON-compatible values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return {"__bytes_base64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if hasattr(value, "item"):
        return json_safe(value.item())
    if hasattr(value, "tolist"):
        return json_safe(value.tolist())
    raise TypeError(f"unsupported source value for JSON serialization: {type(value).__name__}")


def canonical_sha256(value: Any) -> str:
    """Hash canonical JSON representation (not the source file's byte checksum)."""
    payload = json.dumps(json_safe(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def make_record(
    *,
    source_name: str,
    source_record: dict[str, Any],
    source_record_id: str | None,
    source_uri: str,
    source_revision: str,
    source_file_path: str | None = None,
    source_file_sha256: str | None = None,
    licence_identifier: str | None = None,
    licence_evidence_uri: str | None = None,
    licence_status: str = "unknown",
    licence_notes: str | None = None,
    input_text: str,
    conversation: list[dict[str, Any]] | None = None,
    context: Any = None,
    interpretations: list[dict[str, Any]] | None = None,
    source_metadata: dict[str, Any] | None = None,
    mapping_report: list[dict[str, str]] | None = None,
    include_source_record: bool = False,
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
    content_rights_reviewed: bool = False,
) -> dict[str, Any]:
    """Build the UIIB envelope while retaining a hash and optional exact parsed source object."""
    if not source_revision:
        raise ValueError("source_revision is required; use an immutable commit or dataset revision")
    if licence_status not in {"verified", "unverified", "restricted", "unknown"}:
        raise ValueError(f"invalid licence_status: {licence_status}")
    if include_source_record and licence_status != "verified":
        raise ValueError("raw source export requires licence_status='verified'")
    if licence_identifier and "NC" in licence_identifier.upper() and not non_commercial_use_confirmed:
        raise ValueError("this source licence is non-commercial; set non_commercial_use_confirmed=True only after confirming intended use")
    has_conversation_text = bool(input_text) or any(
        isinstance(message, dict) and isinstance(message.get("content"), str)
        for message in (conversation or [])
    )
    if source_name == "WildChat" and has_conversation_text and not content_rights_reviewed:
        raise ValueError("WildChat ODC-By covers database rights, not necessarily individual contents; confirm content-rights review before exporting conversation text")
    if include_source_record and not privacy_reviewed:
        raise ValueError("raw source export requires an explicit privacy_reviewed=True decision")
    source_record = json_safe(source_record)
    source_metadata = json_safe(source_metadata or {})
    context = json_safe(context) if context is not None else None
    conversation = json_safe(conversation) if conversation is not None else None
    source_hash = canonical_sha256(source_record)
    source_id = str(source_record_id) if source_record_id is not None else source_hash
    return {
        "uiib_schema_version": "0.1.0",
        "record_id": f"{source_name.lower()}:{source_id}:{source_hash[:12]}",
        "input": {
            "text": input_text,
            **({"conversation": conversation} if conversation is not None else {}),
            **({"context": context} if context is not None else {}),
        },
        "interpretations": interpretations or [],
        "provenance": {
            "source_name": source_name,
            "source_record_id": str(source_record_id) if source_record_id is not None else None,
            "source_uri": source_uri,
            "source_revision": source_revision,
            "source_file_path": source_file_path,
            "source_file_sha256": source_file_sha256,
            "licence": {
                "identifier": licence_identifier,
                "evidence_uri": licence_evidence_uri,
                "status": licence_status,
                "notes": licence_notes,
            },
            "source_metadata": {
                **(deepcopy(source_metadata) if source_metadata else {}),
                "source_record_sha256_canonical_json": source_hash,
                "source_record_included": bool(include_source_record),
                "content_rights_reviewed": bool(content_rights_reviewed),
                "non_commercial_use_confirmed": bool(non_commercial_use_confirmed),
            },
        },
        "transformation": {
            "adapter_name": source_name.lower(),
            "adapter_version": ADAPTER_VERSION,
            "mapping_notes": [],
            "lossiness": "not_assessed",
            "unmapped_fields": [],
            "mapping_report": mapping_report or [],
            **({"source_record": deepcopy(source_record)} if include_source_record else {}),
        },
    }


def message_text(message: Any) -> str:
    if isinstance(message, str):
        return message
    if not isinstance(message, dict):
        return _json_text(message)
    for key in ("content", "text", "value"):
        value = message.get(key)
        if isinstance(value, str):
            return value
    return _json_text(message)


def loss_summary(report: Iterable[dict[str, str]]) -> tuple[str, list[str]]:
    rows = list(report)
    unmapped = sorted({row["source_path"] for row in rows if row.get("action") == "preserved_only"})
    lossy = any(row.get("action") in {"preserved_only", "omitted", "flattened", "approximated"} for row in rows)
    level = "partial" if lossy else "none_known"
    return level, unmapped


def finalize(record: dict[str, Any], report: list[dict[str, str]]) -> dict[str, Any]:
    level, unmapped = loss_summary(report)
    record["transformation"]["mapping_report"] = report
    record["transformation"]["lossiness"] = level
    record["transformation"]["unmapped_fields"] = unmapped
    record["transformation"]["mapping_notes"] = [
        "Source record was not mutated.",
        "Canonical JSON SHA-256 identifies the parsed source object; it is not a byte-level file checksum.",
        "Raw source object is included only when include_source_record=True.",
    ]
    return record
