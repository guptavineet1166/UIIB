"""Fetch one revision-checked row per source and emit normalized UIIB samples.

No upstream source files are copied. The script verifies each repository's current
main commit equals the pinned revision before requesting row 0 from the Dataset
Viewer API. IntentGrasp is skipped unless non-commercial use is explicitly confirmed.
WildChat is metadata-only because ODC-By does not clear individual conversation text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from uiib.adapters import (
    adapt_thoughttrace,
    adapt_wildchat,
    adapt_intentgrasp,
    adapt_userintentbench,
)
from uiib.validate import validate_record


SOURCES = {
    "thoughttrace": {
        "repo": "SCAI-JHU/ThoughtTrace",
        "revision": "0420f3d8499e477098aac7771fe9c066f2340fb3",
        "config": "default",
        "split": "train",
        "record_id": "user1_task1_conversation1",
        "file_path": "ThoughtTrace.jsonl",
        "file_sha256": "6ee409aeb6e9523c551452fd9ed5b0ffbdd999fe59f9f333c296ab9b97b80dab",
    },
    "intentgrasp": {
        "repo": "yuweiyin/IntentGrasp",
        "revision": "f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6",
        "config": "all",
        "split": "train",
        "record_id": "atis--train--0",
        "file_path": "all/train.parquet",
        "file_sha256": "92614dd2b32acbdd9423974b229fbb18c4b893f41250b56fdf80e2cfa5e8a34a",
    },
    "wildchat": {
        "repo": "allenai/WildChat-4.8M",
        "revision": "c827c6df8fcf008219ffaffa4d1dd77491099367",
        "config": "default",
        "split": "train",
        "record_id": "34f1581760df304d539e2fe4653b40d3",
        "file_path": "data/train-00000-of-00086.parquet",
        "file_sha256": "6df660dca78dd92b865bef09b928992ceb6c913b4f06082315876a5997ad2eaa",
    },
}


def fetch_bytes(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "UIIB-sample-ingest/0.2"})
    with urlopen(request, timeout=120) as response:
        return response.read()


def fetch_json(url: str):
    return json.loads(fetch_bytes(url).decode("utf-8"))


def fetch_userintentbench_sample() -> tuple[dict, dict, dict]:
    repo = "UserIntentBench/UserIntentBench"
    revision = "3089d8e3c5725e1883426e2a6fbf3304746334ad"
    instance_id = "latent-companies-and-products-0ee2aba6--v3-shifting"
    file_path = f"instances/{instance_id}.json"
    base = f"https://huggingface.co/datasets/{repo}/resolve/{revision}"
    revision_info = fetch_json(f"https://huggingface.co/api/datasets/{repo}/revision/{revision}")
    if revision_info.get("sha") != revision:
        raise RuntimeError("UserIntentBench immutable revision could not be confirmed")
    manifest_bytes = fetch_bytes(f"{base}/manifest.json")
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    entries = manifest.get("tasks")
    if not isinstance(entries, list):
        raise RuntimeError("UserIntentBench manifest.json has no tasks array")
    manifest_entry = next(
        (entry for entry in entries if entry.get("instance_id") == instance_id),
        None,
    )
    if manifest_entry is None:
        raise RuntimeError("selected UserIntentBench task is missing from manifest.json")
    if manifest_entry.get("track") != "research_text" or manifest_entry.get("license") != "cc-by-4.0":
        raise RuntimeError("selected UserIntentBench sample is not the expected CC BY research_text task")
    if manifest_entry.get("images"):
        raise RuntimeError("selected UserIntentBench research_text sample unexpectedly references images")
    source_bytes = fetch_bytes(f"{base}/{file_path}")
    source_record = json.loads(source_bytes.decode("utf-8"))
    if source_record.get("instance_id") != instance_id:
        raise RuntimeError("UserIntentBench instance ID does not match pinned manifest entry")
    spec = {
        "repo": repo,
        "revision": revision,
        "record_id": instance_id,
        "file_path": file_path,
        "file_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "manifest_file_path": "manifest.json",
        "manifest_file_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
    }
    return source_record, manifest_entry, spec


def fetch_pinned_row(name: str) -> tuple[dict, dict]:
    spec = SOURCES[name]
    commits_url = f"https://huggingface.co/api/datasets/{spec['repo']}/commits/main"
    commits = fetch_json(commits_url)
    actual_revision = commits[0]["id"] if commits else None
    if actual_revision != spec["revision"]:
        raise RuntimeError(
            f"{name}: main revision changed: expected {spec['revision']}, got {actual_revision}; "
            "refuse to ingest an unpinned sample"
        )
    query = urlencode({
        "dataset": spec["repo"],
        "config": spec["config"],
        "split": spec["split"],
        "offset": 0,
        "length": 1,
    })
    response = fetch_json(f"https://datasets-server.huggingface.co/rows?{query}")
    rows = response.get("rows") or []
    if len(rows) != 1:
        raise RuntimeError(f"{name}: expected exactly one row, received {len(rows)}")
    row = rows[0]["row"]
    commits_after = fetch_json(commits_url)
    revision_after = commits_after[0]["id"] if commits_after else None
    if revision_after != spec["revision"]:
        raise RuntimeError(
            name + ": repository main moved during sample retrieval; expected "
            + spec["revision"] + ", got " + str(revision_after)
        )
    if str(row.get("id") or row.get("conversation_hash")) != spec["record_id"]:
        raise RuntimeError(f"{name}: sample record ID does not match the pinned sample manifest")
    return row, spec


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="data/samples")
    parser.add_argument(
        "--non-commercial-use-confirmed",
        action="store_true",
        help="confirm that the intended IntentGrasp use complies with CC BY-NC-SA 4.0",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    records = []
    ledger = {
        "sample_size_per_source": 1,
        "retrieval": "Hugging Face Dataset Viewer rows API; main revision verified against the pinned full commit SHA immediately before and after each row fetch",
        "source_file_checksum_method": "Upstream Hugging Face LFS SHA-256 metadata; full source shards were not downloaded or re-hashed locally.",
        "raw_upstream_files_copied": False,
        "sources": {},
    }

    for name in ("thoughttrace", "wildchat", "intentgrasp"):
        if name == "intentgrasp" and not args.non_commercial_use_confirmed:
            ledger["sources"][name] = {
                **SOURCES[name],
                "status": "blocked",
                "reason": "CC BY-NC-SA 4.0 requires explicit non-commercial-use confirmation.",
                "records_ingested": 0,
            }
            continue

        source_record, spec = fetch_pinned_row(name)
        common = {
            "source_revision": spec["revision"],
            "source_file_path": spec["file_path"],
            "source_file_sha256": spec["file_sha256"],
            "source_uri": "https://huggingface.co/datasets/" + spec["repo"] + "/blob/" + spec["revision"] + "/" + spec["file_path"],
        }
        if name in ("thoughttrace", "intentgrasp"):
            common["licence_evidence_uri"] = "https://huggingface.co/datasets/" + spec["repo"] + "/blob/" + spec["revision"] + "/README.md"
        else:
            common["licence_evidence_uri"] = "https://huggingface.co/datasets/allenai/WildChat-4.8M/blob/623d9fd5d52ec67850ba45282fa02823baa7a6ed/LICENSE.md"
        if name == "thoughttrace":
            normalized = adapt_thoughttrace(source_record, **common)
        elif name == "wildchat":
            normalized = adapt_wildchat(source_record, metadata_only=True, **common)
        else:
            normalized = adapt_intentgrasp(
                source_record,
                non_commercial_use_confirmed=True,
                **common,
            )
        errors = validate_record(normalized)
        if errors:
            raise RuntimeError(f"{name}: normalized record failed UIIB validation: {errors}")
        records.append(normalized)
        ledger["sources"][name] = {
            **spec,
            "status": "ingested",
            "records_ingested": 1,
            "source_record_id": normalized["provenance"]["source_record_id"],
            "source_record_sha256_canonical_json": normalized["provenance"]["source_metadata"]["source_record_sha256_canonical_json"],
            "normalized_record_id": normalized["record_id"],
            "mapping_lossiness": normalized["transformation"]["lossiness"],
            "mapping_report": normalized["transformation"]["mapping_report"],
            "licence": normalized["provenance"]["licence"],
        }

    with (output_dir / "normalized-samples.jsonl").open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    (output_dir / "ingestion-manifest.json").write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    source_record, manifest_entry, spec = fetch_userintentbench_sample()
    common = {
        "source_revision": spec["revision"],
        "source_file_path": spec["file_path"],
        "source_file_sha256": spec["file_sha256"],
        "manifest_file_path": spec["manifest_file_path"],
        "manifest_file_sha256": spec["manifest_file_sha256"],
        "manifest_entry": manifest_entry,
        "source_uri": "https://huggingface.co/datasets/" + spec["repo"] + "/blob/" + spec["revision"] + "/" + spec["file_path"],
        "licence_evidence_uri": "https://huggingface.co/datasets/" + spec["repo"] + "/blob/" + spec["revision"] + "/README.md",
        "licence_status": "verified",
        "licence_notes": "The pinned README identifies research_text tasks as CC BY 4.0; manifest.json assigns this task CC BY 4.0. No image assets are referenced by this sample.",
    }
    normalized = adapt_userintentbench(source_record, **common)
    errors = validate_record(normalized)
    if errors:
        raise RuntimeError(f"userintentbench: normalized record failed UIIB validation: {errors}")
    records.append(normalized)
    ledger["sources"]["userintentbench"] = {
        **spec,
        "status": "ingested",
        "records_ingested": 1,
        "source_record_id": normalized["provenance"]["source_record_id"],
        "source_record_sha256_canonical_json": normalized["provenance"]["source_metadata"]["source_record_sha256_canonical_json"],
        "normalized_record_id": normalized["record_id"],
        "mapping_lossiness": normalized["transformation"]["lossiness"],
        "mapping_report": normalized["transformation"]["mapping_report"],
        "licence": normalized["provenance"]["licence"],
        "track": manifest_entry["track"],
    }

    with (output_dir / "normalized-samples.jsonl").open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    (output_dir / "ingestion-manifest.json").write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "normalized_records_written": len(records),
        "intentgrasp_status": ledger["sources"]["intentgrasp"]["status"],
        "userintentbench_status": ledger["sources"]["userintentbench"]["status"],
        "output_dir": str(output_dir),
    }, indent=2))


if __name__ == "__main__":
    main()
