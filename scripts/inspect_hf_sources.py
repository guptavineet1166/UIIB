"""Inspect pinned Hugging Face dataset revisions from GitHub Actions.

The report contains repository metadata, file inventory, and structural keys only.
It does not copy source records, prompts, responses, images, or other raw content.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from huggingface_hub import HfApi, hf_hub_download

SOURCES = {
    "thoughttrace": {
        "repo": "SCAI-JHU/ThoughtTrace",
        "revision": "0420f3d8499e477098aac7771fe9c066f2340fb3",
    },
    "wildchat": {
        "repo": "allenai/WildChat-4.8M",
        "revision": "c827c6df8fcf008219ffaffa4d1dd77491099367",
    },
    "intentgrasp": {
        "repo": "yuweiyin/IntentGrasp",
        "revision": "f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6",
    },
    "userintentbench": {
        "repo": "UserIntentBench/UserIntentBench",
        "revision": None,
    },
}

def shape(value: Any, prefix: str = "$", depth: int = 0, out: list | None = None) -> list:
    out = [] if out is None else out
    if len(out) >= 120 or depth > 5:
        return out
    if isinstance(value, dict):
        out.append({"path": prefix, "type": "object", "keys": sorted(map(str, value.keys()))[:100]})
        for key, child in list(value.items())[:60]:
            shape(child, f"{prefix}.{key}", depth + 1, out)
    elif isinstance(value, list):
        out.append({"path": prefix, "type": "array", "length": len(value)})
        if value:
            shape(value[0], prefix + "[0]", depth + 1, out)
    else:
        out.append({"path": prefix, "type": type(value).__name__})
    return out

def main() -> None:
    api = HfApi(token=os.environ.get("HF_TOKEN") or None)
    report = {
        "method": "GitHub Actions runner; Hugging Face Hub API; immutable revision lookup",
        "raw_records_copied": False,
        "sources": {},
    }
    for name, spec in SOURCES.items():
        item = {**spec, "status": "pending"}
        try:
            if spec.get("revision"):
                info = api.dataset_info(
                    spec["repo"], revision=spec["revision"], files_metadata=True
                )
            else:
                latest = api.dataset_info(spec["repo"], files_metadata=True)
                info = api.dataset_info(
                    spec["repo"], revision=latest.sha, files_metadata=True
                )
            files = []
            for sibling in info.siblings:
                lfs = getattr(sibling, "lfs", None)
                files.append({
                    "path": sibling.rfilename,
                    "size": getattr(sibling, "size", None),
                    "lfs_sha256": getattr(lfs, "sha256", None) if lfs else None,
                })
            item.update({
                "status": "accessible",
                "resolved_revision": info.sha,
                "private": info.private,
                "gated": info.gated,
                "files": files,
            })
            if name == "userintentbench":
                file_by_path = {f["path"]: f for f in files}
                token = os.environ.get("HF_TOKEN") or None
                local_readme = hf_hub_download(
                    repo_id=spec["repo"], filename="README.md",
                    revision=info.sha, repo_type="dataset", token=token,
                )
                readme_lines = Path(local_readme).read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines()
                sections = {}
                current = None
                for line in readme_lines:
                    if line.startswith("#"):
                        current = line.strip()
                        sections[current] = []
                    elif current and len("\n".join(sections[current])) < 5000:
                        sections[current].append(line)
                item["readme_sections"] = {
                    heading: "\n".join(lines).strip()[:5000]
                    for heading, lines in sections.items()
                    if re.search(r"files|schema|licen|track|using", heading, re.I)
                }

                manifest_path = "manifest.json"
                manifest_info = {"path": manifest_path, "present": manifest_path in file_by_path}
                manifest_entries = []
                if manifest_path in file_by_path:
                    local_manifest = hf_hub_download(
                        repo_id=spec["repo"], filename=manifest_path,
                        revision=info.sha, repo_type="dataset", token=token,
                    )
                    manifest_value = json.loads(
                        Path(local_manifest).read_text(encoding="utf-8")
                    )
                    manifest_info["shape"] = shape(manifest_value)
                    manifest_info["root_type"] = type(manifest_value).__name__
                    if isinstance(manifest_value, list):
                        manifest_entries = [x for x in manifest_value if isinstance(x, dict)]
                    elif isinstance(manifest_value, dict):
                        for key in ("tasks", "instances", "records", "items", "data"):
                            value = manifest_value.get(key)
                            if isinstance(value, list):
                                manifest_entries = [x for x in value if isinstance(x, dict)]
                                manifest_info["entry_collection_key"] = key
                                break
                        if not manifest_entries and manifest_value and all(
                            isinstance(v, dict) for v in manifest_value.values()
                        ):
                            manifest_entries = list(manifest_value.values())
                            manifest_info["entry_collection_key"] = "mapping_values"
                    manifest_info["entry_count"] = len(manifest_entries)
                    manifest_info["entry_keys"] = sorted({
                        str(key) for entry in manifest_entries for key in entry.keys()
                    })[:120]
                    manifest_by_id = {
                        str(entry.get("instance_id")): entry
                        for entry in manifest_entries if entry.get("instance_id") is not None
                    }
                    sample_entries = {}
                    for entry in manifest_entries:
                        track_name = str(entry.get("track") or "unknown")
                        sample_entries.setdefault(track_name, [])
                        if len(sample_entries[track_name]) < 3:
                            sample_entries[track_name].append({
                                "instance_id": entry.get("instance_id"),
                                "track": entry.get("track"),
                                "license": entry.get("license"),
                                "setting": entry.get("setting"),
                                "multimodal": entry.get("multimodal"),
                                "images": entry.get("images", []),
                            })
                    manifest_info["sample_entries_by_track"] = sample_entries
                    for key in ("track", "license", "licence", "license_id", "licence_id"):
                        counts = {}
                        for entry in manifest_entries:
                            value = entry.get(key)
                            if value is not None:
                                label = str(value)
                                counts[label] = counts.get(label, 0) + 1
                        if counts:
                            manifest_info[key + "_counts"] = counts
                else:
                    manifest_by_id = {}
                item["manifest_inspection"] = manifest_info

                instance_files = [
                    f for f in files
                    if f["path"].startswith("instances/")
                    and f["path"].lower().endswith(".json")
                    and (f["size"] is None or f["size"] <= 2_000_000)
                ]
                from collections import Counter
                top_keys = Counter()
                track_counts = Counter()
                licence_counts = Counter()
                entity_key_counts = Counter()
                predicate_key_counts = Counter()
                shift_key_counts = Counter()
                image_key_counts = Counter()
                projection_key_counts = Counter()
                simulator_key_counts = Counter()
                difficulty_key_counts = Counter()
                verification_key_counts = Counter()
                entity_counts = []
                predicate_counts = []
                shift_counts = []
                image_counts = []
                examples = {}
                schema_signatures = Counter()
                inspected = 0
                errors = []
                for file_meta in instance_files:
                    filename = file_meta["path"]
                    try:
                        local = hf_hub_download(
                            repo_id=spec["repo"], filename=filename,
                            revision=info.sha, repo_type="dataset", token=token,
                        )
                        record = json.loads(Path(local).read_text(encoding="utf-8"))
                        inspected += 1
                        top_keys.update(record.keys())
                        schema_signatures[",".join(sorted(record.keys()))] += 1
                        provenance = record.get("provenance") or {}
                        track = provenance.get("track") or record.get("track")
                        if track is not None:
                            track_counts[str(track)] += 1
                        licence = provenance.get("license") or provenance.get("licence")
                        if licence is not None:
                            licence_counts[str(licence)] += 1
                        graph = record.get("oracle_graph") or record.get("intent_graph") or {}
                        entities = graph.get("entities") or []
                        predicates = graph.get("predicates") or graph.get("edges") or []
                        entity_counts.append(len(entities) if isinstance(entities, list) else 0)
                        predicate_counts.append(len(predicates) if isinstance(predicates, list) else 0)
                        for entry in entities if isinstance(entities, list) else []:
                            if isinstance(entry, dict):
                                entity_key_counts.update(entry.keys())
                        for entry in predicates if isinstance(predicates, list) else []:
                            if isinstance(entry, dict):
                                predicate_key_counts.update(entry.keys())
                        projection = record.get("projection") or {}
                        if isinstance(projection, dict):
                            projection_key_counts.update(projection.keys())
                        shifts = record.get("shifts") or record.get("shift_schedule") or []
                        shift_counts.append(len(shifts) if isinstance(shifts, list) else 0)
                        for entry in shifts if isinstance(shifts, list) else []:
                            if isinstance(entry, dict):
                                shift_key_counts.update(entry.keys())
                        images = record.get("initial_images") or record.get("images") or []
                        image_counts.append(len(images) if isinstance(images, list) else 0)
                        for entry in images if isinstance(images, list) else []:
                            if isinstance(entry, dict):
                                image_key_counts.update(entry.keys())
                        for field, counter in (
                            ("simulator", simulator_key_counts),
                            ("difficulty", difficulty_key_counts),
                            ("verification", verification_key_counts),
                        ):
                            value = record.get(field) or {}
                            if isinstance(value, dict):
                                counter.update(value.keys())
                        profile = {
                            "file": filename,
                            "instance_id": record.get("instance_id"),
                            "manifest_entry": {
                                key: manifest_by_id.get(str(record.get("instance_id")), {}).get(key)
                                for key in ("track", "license", "setting", "multimodal", "images")
                            },
                            "top_level_keys": sorted(record.keys()),
                            "oracle_graph_keys": sorted(graph.keys()) if isinstance(graph, dict) else [],
                            "entity_keys": sorted(entities[0].keys()) if entities and isinstance(entities[0], dict) else [],
                            "predicate_keys": sorted(predicates[0].keys()) if predicates and isinstance(predicates[0], dict) else [],
                            "projection_keys": sorted(projection.keys()) if isinstance(projection, dict) else [],
                            "shift_keys": sorted(shifts[0].keys()) if shifts and isinstance(shifts[0], dict) else [],
                            "image_keys": sorted(images[0].keys()) if images and isinstance(images[0], dict) else [],
                            "shift_count": len(shifts) if isinstance(shifts, list) else 0,
                            "image_count": len(images) if isinstance(images, list) else 0,
                            "entity_count": len(entities) if isinstance(entities, list) else 0,
                            "predicate_count": len(predicates) if isinstance(predicates, list) else 0,
                        }
                        if "base" not in examples:
                            profile["structure"] = shape(record)
                            examples["base"] = profile
                        if profile["shift_count"] > 0 and "shifting" not in examples:
                            profile["structure"] = shape(record)
                            examples["shifting"] = profile
                        if profile["image_count"] > 0 and "multimodal" not in examples:
                            profile["structure"] = shape(record)
                            examples["multimodal"] = profile
                    except Exception as exc:
                        errors.append({"file": filename, "error": type(exc).__name__ + ": " + str(exc)[:300]})
                item["task_inspection"] = {
                    "instance_file_count": len(instance_files),
                    "instance_files_inspected": inspected,
                    "instance_files_pending": len(instance_files) - inspected,
                    "errors": errors[:30],
                    "top_level_field_counts": dict(top_keys),
                    "root_schema_signatures": dict(schema_signatures),
                    "track_counts": dict(track_counts),
                    "licence_counts": dict(licence_counts),
                    "oracle_entity_count_min_max": [min(entity_counts), max(entity_counts)] if entity_counts else [],
                    "oracle_predicate_count_min_max": [min(predicate_counts), max(predicate_counts)] if predicate_counts else [],
                    "shift_count_min_max": [min(shift_counts), max(shift_counts)] if shift_counts else [],
                    "image_count_min_max": [min(image_counts), max(image_counts)] if image_counts else [],
                    "entity_field_counts": dict(entity_key_counts),
                    "predicate_field_counts": dict(predicate_key_counts),
                    "projection_field_counts": dict(projection_key_counts),
                    "shift_field_counts": dict(shift_key_counts),
                    "image_field_counts": dict(image_key_counts),
                    "simulator_field_counts": dict(simulator_key_counts),
                    "difficulty_field_counts": dict(difficulty_key_counts),
                    "verification_field_counts": dict(verification_key_counts),
                    "representative_profiles": examples,
                }
                item["candidate_file_count"] = len(instance_files) + (1 if manifest_info["present"] else 0) + 1
        except Exception as exc:
            item.update({
                "status": "unavailable",
                "error_type": type(exc).__name__,
                "error": str(exc)[:1200],
            })
        report["sources"][name] = item
        print(json.dumps({
            "source": name,
            "status": item["status"],
            "revision": item.get("resolved_revision"),
            "file_count": len(item.get("files", [])),
            "error": item.get("error"),
        }, ensure_ascii=False))
    report["dataset_search"] = {}
    for query in ("UserIntentBench", "User Intent Bench", "user-intent-bench"):
        try:
            hits = list(api.list_datasets(search=query, limit=20))
            report["dataset_search"][query] = [
                {
                    "id": hit.id,
                    "private": getattr(hit, "private", None),
                    "gated": getattr(hit, "gated", None),
                    "downloads": getattr(hit, "downloads", None),
                    "last_modified": str(getattr(hit, "last_modified", None)),
                }
                for hit in hits
            ]
        except Exception as exc:
            report["dataset_search"][query] = {
                "error": type(exc).__name__ + ": " + str(exc)[:800]
            }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/huggingface-source-inspection.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    accessible = sum(v["status"] == "accessible" for v in report["sources"].values())
    print(json.dumps({"accessible_repositories": accessible, "total_repositories": len(SOURCES)}))
    
if __name__ == "__main__":
    main()
