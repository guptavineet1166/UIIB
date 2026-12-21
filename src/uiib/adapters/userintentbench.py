"""Graph-aware, licence-gated adapter for UserIntentBench canonical task JSON.

The initial prompt and initial image references are model-facing input. The full
oracle graph, hidden answer, projections, shifts, and evaluation metadata are
kept in separate ground-truth/evaluation fields and must never be passed to the
model as input.
"""
from __future__ import annotations

from typing import Any

from .base import make_record, finalize


SOURCE_REPO = "UserIntentBench/UserIntentBench"
SOURCE_URL = f"https://huggingface.co/datasets/{SOURCE_REPO}"


def _dict(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"UserIntentBench {field} must be an object")
    return value


def _list(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"UserIntentBench {field} must be an array")
    return value


def adapt_record(
    source_record: dict[str, Any],
    *,
    source_revision: str,
    source_file_path: str | None = None,
    source_file_sha256: str | None = None,
    manifest_file_path: str | None = None,
    manifest_file_sha256: str | None = None,
    manifest_entry: dict[str, Any] | None = None,
    source_uri: str = SOURCE_URL,
    licence_identifier: str | None = None,
    licence_evidence_uri: str | None = None,
    licence_status: str = "unknown",
    include_source_record: bool = False,
    licence_notes: str | None = (
        "Per-task licence is taken from manifest.json. Research tracks declare CC BY 4.0; "
        "coding tasks declare CC BY-NC-SA 4.0. Image assets retain their individual source rights."
    ),
    privacy_reviewed: bool = False,
    non_commercial_use_confirmed: bool = False,
) -> dict[str, Any]:
    """Normalize one canonical UserIntentBench task without leaking hidden labels."""
    if not isinstance(source_record, dict):
        raise ValueError("UserIntentBench source_record must be an object")
    if not source_revision:
        raise ValueError("UserIntentBench requires an immutable source revision")
    if not isinstance(manifest_entry, dict):
        raise ValueError("UserIntentBench requires the matching manifest entry")

    task_id = source_record.get("instance_id") or source_record.get("id")
    manifest_id = manifest_entry.get("instance_id") or manifest_entry.get("id") or manifest_entry.get("task_id")
    if not task_id:
        raise ValueError("UserIntentBench task is missing instance_id")
    if str(manifest_id) != str(task_id):
        raise ValueError(
            f"UserIntentBench manifest mismatch: task {task_id!r} != manifest {manifest_id!r}"
        )

    per_task_licence = manifest_entry.get("license") or manifest_entry.get("licence")
    if not isinstance(per_task_licence, str) or not per_task_licence.strip():
        raise ValueError("UserIntentBench manifest entry is missing its per-task license")
    per_task_licence = per_task_licence.strip().lower()
    if licence_identifier and licence_identifier.strip().lower() != per_task_licence:
        raise ValueError("passed licence_identifier conflicts with the authoritative manifest entry")
    licence_identifier = per_task_licence

    track = manifest_entry.get("track")
    if track not in {"research_text", "research_multimodal", "coding"}:
        raise ValueError(f"unknown UserIntentBench track in manifest: {track!r}")
    setting = manifest_entry.get("setting") or source_record.get("setting")
    if not isinstance(source_record.get("initial_prompt"), str):
        raise ValueError("UserIntentBench initial_prompt must be a string")

    oracle_graph = _dict(source_record.get("oracle_graph"), "oracle_graph")
    entities = _list(oracle_graph.get("entities"), "oracle_graph.entities")
    predicates = _list(oracle_graph.get("predicates"), "oracle_graph.predicates")
    projection = _dict(source_record.get("projection"), "projection")
    initial_images = _list(source_record.get("initial_images", []), "initial_images")
    shifts = _list(source_record.get("shifts", []), "shifts")
    candidate_roots = _list(source_record.get("candidate_roots", []), "candidate_roots")
    simulator = _dict(source_record.get("simulator", {}), "simulator")
    difficulty = _dict(source_record.get("difficulty", {}), "difficulty")
    verification = _dict(source_record.get("verification", {}), "verification")

    source_task_provenance = source_record.get("provenance") or {}
    if not isinstance(source_task_provenance, dict):
        raise ValueError("UserIntentBench provenance must be an object")
    asset_paths = manifest_entry.get("images") or []
    if not isinstance(asset_paths, list):
        raise ValueError("UserIntentBench manifest images must be an array")

    graph = {
        "root_id": oracle_graph.get("root_id"),
        "domain": oracle_graph.get("domain"),
        "nodes": entities,
        "edges": predicates,
        "metadata": oracle_graph.get("metadata") or {},
    }
    for key, value in oracle_graph.items():
        if key not in {"root_id", "domain", "entities", "predicates", "metadata"}:
            graph[key] = value

    metadata = {
        "track": track,
        "setting": setting,
        "domain": source_record.get("domain") or oracle_graph.get("domain"),
        "multimodal": bool(manifest_entry.get("multimodal", source_record.get("multimodal", False))),
        "manifest_entry": manifest_entry,
        "manifest_file_path": manifest_file_path,
        "manifest_file_sha256": manifest_file_sha256,
        "asset_paths": asset_paths,
        "task_provenance": source_task_provenance,
        "ground_truth_visibility": "evaluator_only",
        "warning": "Do not pass ground_truth or evaluation fields to the model under evaluation.",
    }

    report = [
        {"source_path": "initial_prompt", "target_path": "input.text", "action": "mapped", "note": "Only the initial user-facing prompt is model-facing text."},
        {"source_path": "initial_images[*]", "target_path": "input.images", "action": "mapped", "note": "Image references and role metadata are retained; image bytes are not copied."},
        {"source_path": "instance_id", "target_path": "provenance.source_record_id", "action": "mapped", "note": "Canonical task identifier."},
        {"source_path": "setting/domain/multimodal", "target_path": "provenance.source_metadata", "action": "mapped", "note": "Task descriptors are preserved as metadata, not silently injected into the prompt."},
        {"source_path": "manifest_entry.track/license/setting/multimodal/images", "target_path": "provenance.source_metadata.manifest_entry", "action": "mapped", "note": "Per-task track and licence are taken from the canonical manifest."},
        {"source_path": "oracle_graph.root_id/domain/entities/predicates/metadata", "target_path": "ground_truth.intent_graph.root_id/domain/nodes/edges/metadata", "action": "mapped", "note": "Entity and predicate objects remain source-native; this graph is evaluator-only."},
        {"source_path": "projection", "target_path": "ground_truth.projection", "action": "mapped", "note": "Initial visibility projection is evaluator metadata and is not exposed as model input."},
        {"source_path": "candidate_roots", "target_path": "ground_truth.candidate_roots", "action": "mapped", "note": "Verified alternative roots are retained as ambiguity ground truth."},
        {"source_path": "shifts[*]", "target_path": "ground_truth.shifts", "action": "mapped", "note": "Post-shift graphs, deltas, projections, triggers and redirect messages are preserved without flattening."},
        {"source_path": "answer", "target_path": "ground_truth.answer", "action": "mapped", "note": "Hidden task answer is retained separately and must not be supplied to the evaluated model."},
        {"source_path": "difficulty", "target_path": "ground_truth.difficulty", "action": "mapped", "note": "Benchmark difficulty metadata is preserved."},
        {"source_path": "verification", "target_path": "ground_truth.verification", "action": "mapped", "note": "Oracle/projection validation metadata is preserved for evaluator use."},
        {"source_path": "simulator", "target_path": "evaluation.simulator", "action": "mapped", "note": "Simulated-user configuration is evaluation-only."},
        {"source_path": "eval_schedule", "target_path": "evaluation.schedule", "action": "mapped", "note": "Evaluation schedule is kept separate from model-facing input."},
        {"source_path": "provenance", "target_path": "provenance.source_metadata.task_provenance", "action": "mapped", "note": "Generator/oracle model and task provenance are retained."},
    ]

    record = make_record(
        source_name="UserIntentBench",
        source_record=source_record,
        source_record_id=str(task_id),
        source_uri=source_uri,
        source_revision=source_revision,
        source_file_path=source_file_path,
        source_file_sha256=source_file_sha256,
        licence_identifier=licence_identifier,
        licence_evidence_uri=licence_evidence_uri or f"{SOURCE_URL}/blob/{source_revision}/README.md",
        licence_status=licence_status,
        licence_notes=licence_notes,
        privacy_reviewed=privacy_reviewed,
        non_commercial_use_confirmed=non_commercial_use_confirmed,
        input_text=source_record["initial_prompt"],
        interpretations=[],
        source_metadata=metadata,
        mapping_report=report,
        include_source_record=include_source_record,
    )
    record["input"]["images"] = initial_images
    record["ground_truth"] = {
        "answer": source_record.get("answer"),
        "intent_graph": graph,
        "projection": projection,
        "candidate_roots": candidate_roots,
        "shifts": shifts,
        "difficulty": difficulty,
        "verification": verification,
    }
    record["evaluation"] = {
        "simulator": simulator,
        "schedule": source_record.get("eval_schedule"),
    }
    record["transformation"]["mapping_notes"].append(
        "ground_truth and evaluation are evaluator-only; never include them in model input."
    )
    return finalize(record, report)


adapt_userintentbench = adapt_record
