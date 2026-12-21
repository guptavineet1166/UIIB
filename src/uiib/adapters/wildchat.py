"""Adapter for WildChat Parquet/JSON records. No gold intent is invented."""
from __future__ import annotations

from typing import Any
from .base import make_record, message_text, finalize


def adapt_record(
    source_record: dict[str, Any], *, source_revision: str,
    source_file_path: str | None = None, source_file_sha256: str | None = None,
    source_uri: str = "https://huggingface.co/datasets/allenai/WildChat-4.8M",
    licence_identifier: str | None = "ODC-By",
    licence_evidence_uri: str | None = "https://huggingface.co/datasets/allenai/WildChat-4.8M/blob/623d9fd5d52ec67850ba45282fa02823baa7a6ed/LICENSE.md",
    licence_status: str = "unverified", include_source_record: bool = False,
    licence_notes: str | None = "ODC-By covers database rights, not necessarily individual conversation contents; assess content, privacy and data-protection rights separately.",
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
    content_rights_reviewed: bool = False,
    metadata_only: bool = False,
) -> dict[str, Any]:
    messages = source_record.get("conversation") or []
    conversation = []
    user_texts = []
    for message in messages:
        role = "unknown"
        if isinstance(message, dict):
            role = message.get("role") or message.get("type") or "unknown"
            content = message_text(message)
            if metadata_only:
                conversation.append({
                    "role": role,
                    "content_char_count": len(content),
                    **({"timestamp": message["timestamp"]} if message.get("timestamp") is not None else {}),
                    **({"created": message["created"]} if message.get("created") is not None else {}),
                    **({"turn_identifier": message["turn_identifier"]} if message.get("turn_identifier") is not None else {}),
                    **({"language": message["language"]} if message.get("language") is not None else {}),
                })
            else:
                sensitive_keys = {"hashed_ip", "state", "country", "header"}
                preserved_message = {key: value for key, value in message.items() if key not in sensitive_keys}
                preserved_message.setdefault("role", role)
                preserved_message.setdefault("content", content)
                conversation.append(preserved_message)
        else:
            content = message_text(message)
            conversation.append(
                {"role": role, "content_char_count": len(content)}
                if metadata_only else {"role": role, "content": content}
            )
        if role.lower() in {"user", "human"} and content and not metadata_only:
            user_texts.append(content)
    if not conversation:
        # Some exports expose a single turn or alternate schema; preserve text without guessing a label.
        for key in ("text", "prompt", "user_input"):
            if isinstance(source_record.get(key), str):
                user_texts.append(source_record[key])
                break
    report = [
        {"source_path": "conversation[*]", "target_path": "input.conversation", "action": "mapped", "note": "Conversation order, roles and message lengths retained." if metadata_only else "Conversation turn order and role/content retained."},
        {"source_path": "conversation_hash", "target_path": "provenance.source_record_id", "action": "mapped", "note": "Used as source record identifier."},
        {"source_path": "all top-level fields except conversation/conversation_hash/sensitive location identifiers", "target_path": "provenance.source_metadata", "action": "mapped", "note": "Model, moderation and redaction metadata retained."},
        {"source_path": "hashed_ip/state/country/header at conversation and top level", "target_path": "source file only", "action": "preserved_only", "note": "Potentially linkable IP/location/request-header metadata excluded from normalized output; original source file remains unchanged."},
        {"source_path": "gold_intent_annotation", "target_path": "interpretations", "action": "mapped", "note": "No gold intent annotation is supplied by this source; an empty array avoids inventing labels."},
    ]
    if metadata_only:
        metadata = {key: source_record[key] for key in ("model", "timestamp", "turn", "language", "toxic", "redacted") if key in source_record}
        metadata["conversation_count"] = len(messages)
    else:
        metadata = {key: value for key, value in source_record.items() if key not in {"conversation", "conversation_hash", "hashed_ip", "state", "country", "header"}}
    if metadata_only:
        report.append({"source_path": "conversation[*].content", "target_path": "source file only", "action": "preserved_only", "note": "Conversation text is excluded because individual content rights are not established by ODC-By database licensing."})
    record = make_record(
        source_name="WildChat", source_record=source_record,
        source_record_id=source_record.get("conversation_hash"),
        source_uri=source_uri, source_revision=source_revision, source_file_path=source_file_path,
        source_file_sha256=source_file_sha256, licence_identifier=licence_identifier, licence_evidence_uri=licence_evidence_uri,
        licence_status=licence_status, licence_notes=licence_notes, privacy_reviewed=privacy_reviewed, non_commercial_use_confirmed=non_commercial_use_confirmed,
        content_rights_reviewed=content_rights_reviewed, input_text="" if metadata_only else "\n".join(user_texts),
        conversation=conversation, source_metadata=metadata, interpretations=[],
        mapping_report=report, include_source_record=include_source_record,
    )
    return finalize(record, record["transformation"]["mapping_report"])
