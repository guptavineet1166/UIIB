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
                candidates = [
                    f["path"] for f in files
                    if re.search(r"(readme|manifest|task|instance|schema|index)", f["path"], re.I)
                    and f["path"].lower().endswith((".json", ".jsonl", ".md", ".yaml", ".yml"))
                    and (f["size"] is None or f["size"] <= 2_000_000)
                ]
                structures = []
                for filename in candidates[:20]:
                    try:
                        local = hf_hub_download(
                            repo_id=spec["repo"], filename=filename,
                            revision=info.sha, repo_type="dataset",
                            token=os.environ.get("HF_TOKEN") or None,
                        )
                        path = Path(local)
                        if path.suffix.lower() == ".json":
                            value = json.loads(path.read_text(encoding="utf-8"))
                            structures.append({"file": filename, "shape": shape(value)})
                        elif path.suffix.lower() == ".jsonl":
                            with path.open(encoding="utf-8") as stream:
                                first = next((line for line in stream if line.strip()), "{}")
                            structures.append({"file": filename, "shape": shape(json.loads(first))})
                        else:
                            text = path.read_text(encoding="utf-8", errors="replace")
                            structures.append({
                                "file": filename,
                                "headings": [line.strip() for line in text.splitlines() if line.lstrip().startswith("#")][:80],
                            })
                    except Exception as exc:
                        structures.append({"file": filename, "inspection_error": type(exc).__name__ + ": " + str(exc)})
                item["structural_inspection"] = structures
                item["candidate_file_count"] = len(candidates)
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
