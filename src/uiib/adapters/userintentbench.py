"""Conservative adapter for UserIntentBench canonical JSON task instances."""
from __future__ import annotations

from typing import Any
from .base import make_record, finalize


def adapt_record(
    source_record: dict[str, Any], *, source_revision: str,
    source_file_path: str | None = None, source_file_sha256: str | None = None,
    manifest_file_path: str | None = None, manifest_file_sha256: str | None = None,
    manifest_entry: dict[str, Any] | None = None,
    source_uri: str = "https://huggingface.co/datasets/JingmingChen/UserIntentBench",
    licence_identifier: str | None = None,
    licence_evidence_uri: str | None = "https://huggingface.co/datasets/JingmingChen/UserIntentBench",
    licence_status: str = "unknown", include_source_record: bool = False,
    licence_notes: str | None = "Licence is per task and asset; use the manifest and asset provenance rather than repository-level badges.",
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
) -> dict[str, Any]:
    """Provisional prompt-only adapter; graph-aware mapping is blocked pending canonical JSON access.

    The manifest is authoritative for per-task track/licence metadata. Graph keys currently
    detected from the dataset card are not assumed to be canonical field names. If graph fields
    are present, the report marks them omitted unless the complete raw source object is explicitly
    retained after the licence/privacy gates. Do not treat this adapter as graph-complete.
    """
    manifest_entry = manifest_entry or {}
    prompt = None
    for key in ("initial_prompt", "prompt", "user_prompt", "initial_user_prompt", "initial_message"):
        candidate = source_record.get(key)
        if isinstance(candidate, str):
            prompt = candidate
            break
        if isinstance(candidate, dict):
            for nested_key in ("text", "content", "prompt", "message"):
                if isinstance(candidate.get(nested_key), str):
                    prompt = candidate[nested_key]
                    break
            if prompt is not None:
                break
    if prompt is None and isinstance(source_record.get("input"), dict):
        for nested_key in ("text", "content", "prompt"):
            if isinstance(source_record["input"].get(nested_key), str):
                prompt = source_record["input"][nested_key]
                break
    if prompt is None:
        prompt = ""
    task_id = (
        source_record.get("instance_id") or source_record.get("id")
        or manifest_entry.get("instance_id") or manifest_entry.get("id")
    )
    per_task_license = (
        manifest_entry.get("license") or manifest_entry.get("licence")
        or manifest_entry.get("license_id") or manifest_entry.get("licence_id")
        or source_record.get("license") or source_record.get("licence")
        or source_record.get("license_id") or source_record.get("licence_id")
    )
    if per_task_license and licence_identifier is None:
        licence_identifier = str(per_task_license)
    per_task_status = manifest_entry.get("license_status") or manifest_entry.get("licence_status") or licence_status
    per_task_evidence_uri = manifest_entry.get("license_evidence_uri") or manifest_entry.get("licence_evidence_uri") or licence_evidence_uri
    per_task_notes = manifest_entry.get("license_notes") or manifest_entry.get("licence_notes") or licence_notes
    track = manifest_entry.get("track") or source_record.get("track")
    metadata = {
        "track": track,
        "setting": manifest_entry.get("setting") or source_record.get("setting"),
        "manifest_entry": manifest_entry,
        "manifest_file_path": manifest_file_path,
        "manifest_file_sha256": manifest_file_sha256,
        "contains_hidden_answer": any(
            key in source_record for key in ("hidden_answer", "oracle_intent_graph", "intent_graph")
        ),
    }
    report = [
        {"source_path": "initial_prompt", "target_path": "input.text", "action": "mapped", "note": "Only the initial visible prompt is normalized as input text."},
        {"source_path": "manifest.license", "target_path": "provenance.licence", "action": "mapped", "note": "Per-task licence must be passed from manifest; never infer from repository-wide licence tags."},
    ]
    graph_keys = ("intent_graph", "oracle_intent_graph", "projection", "shift_schedule", "candidate_roots", "simulator_config", "difficulty", "evidence", "provenance")
    if any(key in source_record for key in graph_keys):
        if include_source_record:
            report.append({"source_path": "/".join(graph_keys), "target_path": "transformation.source_record", "action": "preserved_only", "note": "The complete canonical source object is included unchanged; graph-aware normalization remains pending canonical task inspection."})
        else:
            report.append({"source_path": "/".join(graph_keys), "target_path": "none", "action": "omitted", "note": "Graph semantics, visibility, latent intent, shift deltas and generation metadata are not present in this normalized output; canonical task inspection is required before graph-aware mapping."})
    image_refs = source_record.get("images") or manifest_entry.get("images")
    if image_refs:
        metadata["image_references"] = image_refs
        report.append({"source_path": "images/*", "target_path": "provenance.source_metadata.image_references", "action": "mapped", "note": "Asset references are retained; image bytes are not copied or redistributed."})
    record = make_record(
        source_name="UserIntentBench", source_record=source_record,
        source_record_id=str(task_id) if task_id is not None else None,
        source_uri=source_uri, source_revision=source_revision, source_file_path=source_file_path,
        source_file_sha256=source_file_sha256, licence_identifier=licence_identifier, licence_evidence_uri=per_task_evidence_uri,
        licence_status=per_task_status, licence_notes=per_task_notes, privacy_reviewed=privacy_reviewed, non_commercial_use_confirmed=non_commercial_use_confirmed, input_text=prompt,
        context={"track": track}, interpretations=[], source_metadata=metadata,
        mapping_report=report, include_source_record=include_source_record,
    )
    return finalize(record, record["transformation"]["mapping_report"])
