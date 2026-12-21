"""Adapter for ThoughtTrace conversation JSON/JSONL records."""
from __future__ import annotations

from typing import Any
from .base import make_record, message_text, finalize


def adapt_record(
    source_record: dict[str, Any], *, source_revision: str,
    source_uri: str = "https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace",
    licence_identifier: str | None = "CC-BY-4.0",
    licence_evidence_uri: str | None = "https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace",
    licence_status: str = "unverified", include_source_record: bool = False,
) -> dict[str, Any]:
    messages = source_record.get("messages") or []
    conversation = []
    reasons = []
    report = [
        {"source_path": "messages[*].content", "target_path": "input.conversation", "action": "mapped", "note": "Message sequence and speaker role retained."},
        {"source_path": "messages[*].reasons", "target_path": "interpretations", "action": "mapped", "note": "Self-reported user reasons are intent evidence, not inferred labels."},
        {"source_path": "messages[*].reactions", "target_path": "transformation.source_record", "action": "preserved_only", "note": "Assistant-response reactions are not user-intent labels; original source file remains unchanged."},
        {"source_path": "survey_answers", "target_path": "provenance.source_metadata", "action": "preserved_only", "note": "Demographic/survey data are not normalized; original source file remains unchanged. Raw record copying is opt-in and privacy-sensitive."},
    ]
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            conversation.append({"role": "unknown", "content": message_text(message)})
            continue
        role = message.get("type") or message.get("role") or "unknown"
        conversation.append({
            "role": role,
            "content": message_text(message.get("content", message.get("text", ""))),
            **({"timestamp": message["timestamp"]} if message.get("timestamp") is not None else {}),
            **({"source_message_id": message["id"]} if message.get("id") is not None else {}),
        })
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
    metadata = {key: source_record.get(key) for key in (
        "model_name", "model_provider", "created_at", "updated_at", "conversation_id"
    ) if key in source_record}
    record = make_record(
        source_name="ThoughtTrace", source_record=source_record,
        source_record_id=source_record.get("id"), source_uri=source_uri,
        source_revision=source_revision, licence_identifier=licence_identifier,
        licence_evidence_uri=licence_evidence_uri, licence_status=licence_status,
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
