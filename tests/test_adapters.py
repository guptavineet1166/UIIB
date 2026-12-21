from copy import deepcopy
import hashlib

from uiib.io import sha256_file

from uiib.adapters import (
    adapt_thoughttrace, adapt_wildchat, adapt_intentgrasp, adapt_userintentbench,
)
from uiib.validate import validate_record


REV = "fixture-revision-001"


def assert_valid(record):
    assert validate_record(record) == []
    assert record["provenance"]["source_metadata"]["source_record_sha256_canonical_json"]
    assert record["transformation"]["mapping_report"]


def test_thoughttrace_preserves_reasons_and_reactions_without_mutation():
    source = {
        "id": "tt-1", "task_summary": "Plan a trip", "task_expectation": "Useful options",
        "messages": [
            {"type": "user", "content": "Help me plan a trip", "reasons": [{"content": "I want options", "label": "task_motivation"}]},
            {"type": "assistant", "content": "Where?", "reactions": [{"content": "Good question", "label": "affirmation"}]},
        ],
        "survey_answers": [{"age": "30"}],
    }
    original = deepcopy(source)
    out = adapt_thoughttrace(source, source_revision=REV, include_source_record=True, licence_status="verified", privacy_reviewed=True)
    assert source == original
    assert out["interpretations"][0]["intent_text"] == "I want options"
    assert out["transformation"]["source_record"] == source
    assert out["transformation"]["lossiness"] == "partial"
    assert_valid(out)


def test_wildchat_does_not_invent_gold_intent():
    source = {
        "conversation_hash": "abc123", "conversation": [
            {"role": "user", "content": "Find a quiet hotel"},
            {"role": "assistant", "content": "What city?"},
        ],
        "language": "English", "redacted": True,
    }
    out = adapt_wildchat(source, source_revision=REV, content_rights_reviewed=True)
    assert out["input"]["text"] == "Find a quiet hotel"
    assert out["interpretations"] == []
    assert out["input"]["conversation"][0]["content"] == "Find a quiet hotel"
    assert_valid(out)


def test_intentgrasp_retains_multi_answer_options_and_indices():
    source = {
        "id": "ig-1", "speaker": "user", "context": "A user asks for help",
        "question": "What do they want?", "options": ["A", "B", "C"],
        "answer_intent": ["A", "C"], "answer_index": [0, 2],
        "metadata": {"intent_type": "multiple", "is_synthetic": False},
    }
    out = adapt_intentgrasp(source, source_revision=REV, non_commercial_use_confirmed=True)
    assert len(out["interpretations"]) == 2
    assert out["interpretations"][1]["source_label"]["answer_index"] == 2
    assert_valid(out)


def test_userintentbench_maps_graph_shifts_and_keeps_hidden_targets_out_of_input():
    source = {
        "instance_id": "uib-1",
        "setting": "shifting",
        "domain": "travel",
        "multimodal": False,
        "initial_prompt": "Help me plan a trip.",
        "initial_images": [],
        "answer": "A trip matching the complete hidden intent.",
        "oracle_graph": {
            "root_id": "r1",
            "domain": "travel",
            "entities": [{"id": "e1", "name": "destination", "fuzzed": False}],
            "predicates": [{"id": "p1", "subject": "e1", "relation": "in_country", "objects": ["e2"]}],
            "metadata": {"rubric_version": "1"},
        },
        "projection": {"visible_entity_ids": ["e1"], "visible_predicate_ids": []},
        "candidate_roots": [{"root_id": "r2", "reason": "plausible alternative"}],
        "shifts": [{
            "shift_id": "s1", "shift_type": "redirect", "trigger": "user correction",
            "update_message": "Change the destination.", "active_graph": {"root_id": "r1"},
            "delta": {"added": ["e3"]}, "projection": {"visible_entity_ids": ["e1", "e3"]},
        }],
        "simulator": {"reveal_policy": "on_request", "allow_corrections": True},
        "difficulty": {"num_shifts": 1, "hidden_constraints": 2},
        "verification": {"oracle_valid": True, "projection_valid": True},
        "eval_schedule": None,
        "provenance": {"generator_model": "fixture-generator", "oracle_model": "fixture-oracle"},
    }
    manifest_entry = {
        "instance_id": "uib-1", "track": "research_text", "license": "cc-by-4.0",
        "setting": "shifting", "multimodal": False, "images": [],
    }
    original = deepcopy(source)
    out = adapt_userintentbench(
        source, source_revision=REV, source_file_path="instances/uib-1.json",
        manifest_file_path="manifest.json", manifest_file_sha256="a" * 64,
        manifest_entry=manifest_entry, licence_status="verified",
    )
    assert source == original
    assert out["input"]["text"] == "Help me plan a trip."
    assert out["input"]["images"] == []
    assert out["ground_truth"]["intent_graph"]["nodes"] == source["oracle_graph"]["entities"]
    assert out["ground_truth"]["intent_graph"]["edges"] == source["oracle_graph"]["predicates"]
    assert out["ground_truth"]["projection"] == source["projection"]
    assert out["ground_truth"]["shifts"] == source["shifts"]
    assert out["ground_truth"]["answer"] == source["answer"]
    assert out["evaluation"]["simulator"] == source["simulator"]
    assert "answer" not in out["input"]
    assert "oracle_graph" not in out["input"]
    assert all(row["action"] == "mapped" for row in out["transformation"]["mapping_report"])
    assert out["transformation"]["lossiness"] == "none_known"
    assert out["provenance"]["licence"]["identifier"] == "cc-by-4.0"
    assert_valid(out)


def test_userintentbench_coding_track_requires_non_commercial_confirmation():
    source = {
        "instance_id": "uib-nc", "initial_prompt": "Build a site.",
        "oracle_graph": {"root_id": "r", "entities": [], "predicates": []},
        "projection": {}, "initial_images": [], "shifts": [], "candidate_roots": [],
        "simulator": {}, "difficulty": {}, "verification": {},
    }
    try:
        adapt_userintentbench(
            source, source_revision=REV,
            manifest_entry={
                "instance_id": "uib-nc", "track": "coding",
                "license": "cc-by-nc-sa-4.0", "images": [],
            },
            licence_status="verified",
        )
    except ValueError as exc:
        assert "non-commercial" in str(exc)
    else:
        raise AssertionError("UserIntentBench coding track requires non-commercial confirmation")


def test_userintentbench_requires_exact_manifest_join():
    source = {
        "instance_id": "uib-1", "initial_prompt": "Help me.",
        "oracle_graph": {"root_id": "r", "entities": [], "predicates": []},
        "projection": {}, "initial_images": [], "shifts": [], "candidate_roots": [],
        "simulator": {}, "difficulty": {}, "verification": {},
    }
    try:
        adapt_userintentbench(
            source, source_revision=REV,
            manifest_entry={
                "instance_id": "different-id", "track": "research_text",
                "license": "cc-by-4.0",
            },
        )
    except ValueError as exc:
        assert "manifest mismatch" in str(exc)
    else:
        raise AssertionError("manifest join must be exact")


def test_canonical_hash_stable_and_raw_record_optional():
    source = {"id": "x", "question": "q"}
    a = adapt_intentgrasp(source, source_revision=REV, non_commercial_use_confirmed=True)
    b = adapt_intentgrasp(source, source_revision=REV, non_commercial_use_confirmed=True)
    assert a["provenance"]["source_metadata"]["source_record_sha256_canonical_json"] == b["provenance"]["source_metadata"]["source_record_sha256_canonical_json"]
    assert "source_record" not in a["transformation"]


def test_raw_source_export_requires_verified_licence_and_privacy_review():
    source = {"id": "x", "question": "q"}
    try:
        adapt_intentgrasp(source, source_revision=REV, include_source_record=True, non_commercial_use_confirmed=True)
    except ValueError as exc:
        assert "licence_status" in str(exc)
    else:
        raise AssertionError("raw source export must be gated")


def test_intentgrasp_requires_non_commercial_confirmation():
    source = {"id": "ig-nc", "question": "q", "answer_intent": ["intent"]}
    try:
        adapt_intentgrasp(source, source_revision=REV)
    except ValueError as exc:
        assert "non-commercial" in str(exc)
    else:
        raise AssertionError("CC BY-NC-SA use must be explicitly confirmed")


def test_wildchat_requires_content_rights_review():
    try:
        adapt_wildchat({"conversation_hash": "x", "conversation": [{"role": "user", "content": "prompt"}]}, source_revision=REV)
    except ValueError as exc:
        assert "content-rights review" in str(exc)
    else:
        raise AssertionError("WildChat content-rights review must be explicit")


def test_userintentbench_coding_track_requires_non_commercial_confirmation():
    source = {
        "instance_id": "uib-nc", "initial_prompt": "Build a code example",
        "oracle_graph": {"root_id": "r", "entities": [], "predicates": []},
        "projection": {}, "initial_images": [], "shifts": [], "candidate_roots": [],
        "simulator": {}, "difficulty": {}, "verification": {},
    }
    try:
        adapt_userintentbench(
            source, source_revision=REV,
            manifest_entry={
                "instance_id": "uib-nc", "track": "coding",
                "license": "cc-by-nc-sa-4.0", "images": [],
            },
        )
    except ValueError as exc:
        assert "non-commercial" in str(exc)
    else:
        raise AssertionError("UserIntentBench NC track must be explicitly confirmed")


def test_source_file_sha256_is_byte_level(tmp_path):
    path = tmp_path / "fixture.jsonl"
    payload = b'{"id":"a"}\\n'
    path.write_bytes(payload)
    assert sha256_file(path) == hashlib.sha256(payload).hexdigest()


def test_wildchat_metadata_only_does_not_export_content_or_require_content_rights_review():
    source = {
        "conversation_hash": "wc-meta-1", "model": "gpt-test",
        "timestamp": "2023-01-01T00:00:00", "turn": 1, "language": "en",
        "conversation": [
            {"role": "user", "content": "private prompt", "hashed_ip": "hash", "country": "XX"},
            {"role": "assistant", "content": "private response"},
        ],
        "hashed_ip": "hash", "country": "XX",
    }
    out = adapt_wildchat(source, source_revision=REV, metadata_only=True)
    assert out["input"]["text"] == ""
    assert out["input"]["conversation"] == [
        {"role": "user", "content_char_count": 14},
        {"role": "assistant", "content_char_count": 16},
    ]
    assert "private prompt" not in str(out)
    assert "'hash'" not in str(out)
    assert "'XX'" not in str(out)
    assert out["transformation"]["lossiness"] == "partial"
    assert_valid(out)
