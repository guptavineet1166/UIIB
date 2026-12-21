"""Adapter for IntentGrasp structured multiple-choice intent records."""
from __future__ import annotations

from typing import Any
from .base import make_record, finalize


def adapt_record(
    source_record: dict[str, Any], *, source_revision: str,
    source_file_path: str | None = None, source_file_sha256: str | None = None,
    source_uri: str = "https://huggingface.co/datasets/yuweiyin/IntentGrasp",
    licence_identifier: str | None = "CC-BY-NC-SA-4.0",
    licence_evidence_uri: str | None = "https://huggingface.co/datasets/yuweiyin/IntentGrasp/blob/f8d0bdf/README.md",
    licence_status: str = "unverified", include_source_record: bool = False,
    licence_notes: str | None = "Dataset card declares CC BY-NC-SA 4.0; non-commercial and share-alike conditions apply. Review 49 upstream corpus attributions/licences.",
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
) -> dict[str, Any]:
    context = source_record.get("context") or ""
    question = source_record.get("question") or ""
    options = source_record.get("options") or []
    answers = source_record.get("answer_intent") or []
    indices = source_record.get("answer_index") or []
    interpretations = []
    for answer_index, answer in enumerate(answers):
        if isinstance(answer, str) and answer.strip():
            interpretations.append({
                "intent_text": answer,
                "source_label": {
                    "answer_index": indices[answer_index] if answer_index < len(indices) else None,
                    "options": options,
                },
                "evidence": ["answer_intent"],
                "intent_type": "gold_intent_label",
                "is_ambiguous": len(answers) > 1,
            })
    metadata = dict(source_record.get("metadata") or {})
    metadata.update({
        "speaker": source_record.get("speaker"),
        "text_form": (source_record.get("metadata") or {}).get("text_form"),
        "intent_type": (source_record.get("metadata") or {}).get("intent_type"),
    })
    report = [
        {"source_path": "context/question", "target_path": "input.text/input.context", "action": "mapped", "note": "Context and question retained as separate fields; input.text carries the question."},
        {"source_path": "options", "target_path": "interpretations[*].source_label.options", "action": "mapped", "note": "All candidate options retained with each gold label."},
        {"source_path": "answer_intent/answer_index", "target_path": "interpretations", "action": "mapped", "note": "Supports single- and multi-answer cases; original indices retained."},
        {"source_path": "metadata", "target_path": "provenance.source_metadata", "action": "mapped", "note": "Source dataset, split, synthetic/sensitive flags and domain/topic metadata retained."},
    ]
    record = make_record(
        source_name="IntentGrasp", source_record=source_record,
        source_record_id=source_record.get("id"), source_uri=source_uri,
        source_revision=source_revision, source_file_path=source_file_path,
        source_file_sha256=source_file_sha256, licence_identifier=licence_identifier,
        licence_evidence_uri=licence_evidence_uri, licence_status=licence_status, licence_notes=licence_notes, privacy_reviewed=privacy_reviewed, non_commercial_use_confirmed=non_commercial_use_confirmed,
        input_text=question, context={"context": context, "options": options},
        interpretations=interpretations, source_metadata=metadata,
        mapping_report=report, include_source_record=include_source_record,
    )
    return finalize(record, record["transformation"]["mapping_report"])
