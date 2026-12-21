"""Adapter for ThoughtTrace conversation JSON/JSONL records."""
from __future__ import annotations

from typing import Any
from .base import make_record, message_text, finalize


def adapt_record(
    source_record: dict[str, Any], *, source_revision: str,
    source_file_path: str | None = None, source_file_sha256: str | None = None,
    source_uri: str = "https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace",
    licence_identifier: str | None = "CC-BY-4.0",
    licence_evidence_uri: str | None = "https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace/blob/b21f76dbcb13d3280257d83dcb57605120ccbe99/README.md",
    licence_status: str = "unverified", include_source_record: bool = False,
    licence_notes: str | None = "Dataset card declares CC BY 4.0; retain attribution and assess privacy/data-protection obligations.",
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
) -> dict[str, Any]:
    messages = source_record.get("messages") or []
    conversation = []
    reasons = []
    report = [
        {"source_path": "messages[*].content", "target_path": "input.conversation", "action": "mapped", "note": "Message sequence and speaker role retained."},
        {"source_path": "messages[*].reasons", "target_path": "interpretations", "action": "mapped", "note": "Self-reported user reasons are intent evidence, not inferred labels."},
        {"source_path": "messages[*].reactions", "target_path": "input.conversation[*].reactions", "action": "mapped", "note": "Assistant-response reactions remain in the source-native message object and are not promoted to intent labels."},
        {"source_path": "all top-level fields except id/messages/survey_answers", "target_path": "provenance.source_metadata", "action": "mapped", "note": "Task summaries, model and session metadata are retained."},
    ]
    if "survey_answers" in source_record:
        report.append({"source_path": "survey_answers", "target_path": "source file only", "action": "preserved_only", "note": "Demographic/occupation fields are excluded from normalized output by default; original source file remains unchanged."})
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            conversation.append({"role": "unknown", "content": message_text(message)})
            continue
        role = message.get("type") or message.get("role") or "unknown"
        preserved_message = dict(message)
        preserved_message.setdefault("role", role)
        preserved_message.setdefault("content", message_text(message.get("content", message.get("text", ""))))
        conversation.append(preserved_message)
        for thought in message.get("reasons") or []:
            if not isinstance(thought, dict):
                continue
            text = thought.get("content") or thought.get("text")
            if isinstance(text, str) and text.strip():
                reasons.append({
                    "intent_text": text,
                    "source_label": thought.get("label"),
                    "evidence": [f"messages[{index}].reasons"],
                    "intent_type": "self_reported_reason",
                    "is_ambiguous": None,
                })
    user_text = "\n".join(
        item["content"] for item in conversation if item.get("role") == "user" and item.get("content")
    )
    if not user_text:
        user_text = source_record.get("task_summary") or ""
    context = {
        "task_summary": source_record.get("task_summary"),
        "task_expectation": source_record.get("task_expectation"),
    }
    metadata = {key: value for key, value in source_record.items() if key not in {"messages", "id", "survey_answers"}}
    record = make_record(
        source_name="ThoughtTrace", source_record=source_record,
        source_record_id=source_record.get("id"), source_uri=source_uri,
        source_revision=source_revision, source_file_path=source_file_path,
        source_file_sha256=source_file_sha256, licence_identifier=licence_identifier,
        licence_evidence_uri=licence_evidence_uri, licence_status=licence_status, licence_notes=licence_notes, privacy_reviewed=privacy_reviewed, non_commercial_use_confirmed=non_commercial_use_confirmed,
        input_text=user_text, conversation=conversation, context=context,
        interpretations=reasons, source_metadata=metadata,
        mapping_report=report, include_source_record=include_source_record,
    )
    if not reasons:
        record["transformation"]["mapping_report"].append({
            "source_path": "task_summary/task_expectation",
            "target_path": "input.context",
            "action": "mapped",
            "note": "Post-task summaries remain contextual evidence; not promoted to gold intent labels.",
        })
    return finalize(record, record["transformation"]["mapping_report"])
