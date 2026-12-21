# Upstream source lock and provenance notes

Pins below are full immutable Hugging Face dataset commit SHAs. The small-sample workflow verifies the current `main` SHA against each pin before and after querying the Dataset Viewer API; it refuses ingestion if the repository has moved. The viewer API returns parsed rows, not original file bytes. File checksums below are the Hub's LFS SHA-256 metadata; the source shards were not downloaded in full for this small-sample run.

| Source | Pinned revision | Sample source file | Upstream file SHA-256 | Declared licence | Sample status |
|---|---|---|---|---|---|
| ThoughtTrace | `0420f3d8499e477098aac7771fe9c066f2340fb3` | `ThoughtTrace.jsonl` (29,915,720 bytes) | `6ee409aeb6e9523c551452fd9ed5b0ffbdd999fe59f9f333c296ab9b97b80dab` | CC BY 4.0 | 1 normalized record ingested; survey answers excluded; raw source object not copied |
| WildChat-4.8M | `c827c6df8fcf008219ffaffa4d1dd77491099367` | `data/train-00000-of-00086.parquet` (125,527,585 bytes) | `6df660dca78dd92b865bef09b928992ceb6c913b4f06082315876a5997ad2eaa` | ODC-By 1.0 database rights | 1 metadata-only record ingested; conversation text and linkable metadata excluded |
| IntentGrasp | `f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6` | `all/train.parquet` (44,518,728 bytes) | `92614dd2b32acbdd9423974b229fbb18c4b893f41250b56fdf80e2cfa5e8a34a` | CC BY-NC-SA 4.0 | 1 viewer row inspected; 0 records ingested pending explicit non-commercial-use confirmation |
| UserIntentBench | `e318dd0f38661649008bd041f24e0cf358bf18ee` | `manifest.json`; `instances/<instance_id>.json` | Not retrieved | Research track CC BY 4.0; coding track CC BY-NC-SA 4.0; image rights vary | Canonical manifest and task JSON inaccessible to connected HF account during this run; graph adapter pending |

## Sample record identifiers

- ThoughtTrace: `user1_task1_conversation1`; normalized record `thoughttrace:user1_task1_conversation1:742380c32d48`.
- WildChat: `34f1581760df304d539e2fe4653b40d3`; normalized record `wildchat:34f1581760df304d539e2fe4653b40d3:b7152cdd7e38`.
- IntentGrasp: `atis--train--0`; inspected only, not exported.
- UserIntentBench: no canonical task record ID verified from the source files.

## Access and rights findings

- Hugging Face authentication is active as `@guptavineet116`, with `read-repos` scope. Nevertheless, the Hugging Face dataset metadata provider returned `not_found` (or private) for `JingmingChen/UserIntentBench`; the dataset viewer rows endpoint returned HTTP 401, and raw manifest/instance retrieval also returned 401/404. Search-indexed README and file-list metadata describe the benchmark, but those are not substitutes for canonical task-file inspection.
- WildChat's ODC-By licence covers database rights, not necessarily individual conversation contents. The adapter therefore emits only message roles, message lengths and non-linkable top-level metadata for this sample. No user/assistant text is redistributed.
- IntentGrasp's CC BY-NC-SA condition is enforced by the adapter and ingestion script. The sample is not exported until the intended use is explicitly confirmed as non-commercial.
- UserIntentBench licence resolution must be per task and per asset. Never infer from repository-level licence badges.
- `source_file_sha256` values in this lock are upstream LFS metadata checksums. The complete source files were not downloaded and re-hashed locally. Each normalized record separately carries a canonical-JSON SHA-256 of the parsed row returned by the viewer API; that is not a file-byte checksum.

## Remaining before full integration

1. Obtain access to the UserIntentBench canonical manifest and at least one canonical instance JSON. Inspect the actual field names, node/edge typing, graph IDs, projection visibility, shift deltas, candidate roots, image references, simulator configuration, difficulty and provenance before designing graph mappings.
2. Confirm whether the intended IntentGrasp use is non-commercial under CC BY-NC-SA 4.0 before exporting a sample.
3. If file-byte verification is required, download only the selected source shard(s) and compare their computed SHA-256 values with the Hub metadata.
4. Keep original source files read-only and normalized outputs separate.
