# Upstream source lock and provenance notes

Pins below are full immutable Hugging Face dataset commit SHAs. ThoughtTrace and WildChat samples were retrieved through the Dataset Viewer API with the repository's current main revision checked against the pin before and after retrieval. UserIntentBench was retrieved directly from Hub resolve URLs at its immutable commit; its manifest and selected canonical instance file were SHA-256 hashed from the fetched bytes. IntentGrasp was not sampled because the non-commercial-use condition remains unconfirmed.

| Source | Pinned revision | Sample source file | Source file SHA-256 | Declared licence | Sample status |
|---|---|---|---|---|---|
| ThoughtTrace | `0420f3d8499e477098aac7771fe9c066f2340fb3` | `ThoughtTrace.jsonl` (29,915,720 bytes) | `6ee409aeb6e9523c551452fd9ed5b0ffbdd999fe59f9f333c296ab9b97b80dab` (Hub LFS metadata) | CC BY 4.0 | 1 normalized record ingested; survey answers excluded; raw source object not copied |
| WildChat-4.8M | `c827c6df8fcf008219ffaffa4d1dd77491099367` | `data/train-00000-of-00086.parquet` (125,527,585 bytes) | `6df660dca78dd92b865bef09b928992ceb6c913b4f06082315876a5997ad2eaa` (Hub LFS metadata) | ODC-By 1.0 database rights | 1 metadata-only record ingested; conversation text and linkable metadata excluded |
| IntentGrasp | `f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6` | `all/train.parquet` (44,518,728 bytes) | `92614dd2b32acbdd9423974b229fbb18c4b893f41250b56fdf80e2cfa5e8a34a` (Hub LFS metadata) | CC BY-NC-SA 4.0 | 0 normalized records; blocked pending explicit non-commercial-use confirmation |
| UserIntentBench | `3089d8e3c5725e1883426e2a6fbf3304746334ad` | `instances/latent-companies-and-products-0ee2aba6--v3-shifting.json` (71,242 bytes) | `f3da382aec181ce6cfc85a3d520360577789b77391f0e6183aa713a5c16d7ddb` (computed from fetched bytes) | CC BY 4.0, research_text track | 1 graph-aware normalized record ingested; one shift preserved; no image assets referenced |

## UserIntentBench canonical source inspection

- Correct repository ID: [UserIntentBench/UserIntentBench](https://huggingface.co/datasets/UserIntentBench/UserIntentBench). The earlier `JingmingChen/UserIntentBench` identifier was incorrect.
- Immutable revision: `3089d8e3c5725e1883426e2a6fbf3304746334ad`.
- Repository inventory: 1,204 files = 256 canonical instance JSON files, 944 image files and 4 top-level files (`.gitattributes`, `README.md`, `manifest.json`, `tasks.parquet`).
- Canonical instance JSON inspection: 256 total / 256 inspected / 0 pending / 0 errors.
- Manifest: `manifest.json`, 256 task entries; tracks: 92 research_text, 71 research_multimodal, 93 coding. Licence counts: 163 CC BY 4.0 and 93 CC BY-NC-SA 4.0.
- The README identifies the JSON instances plus images as canonical; `tasks.parquet` is a derived browsing view. The selected research_text task is non-multimodal and has no image references.
- The graph-aware adapter maps `oracle_graph.entities` to graph nodes and `oracle_graph.predicates` to edges without flattening their source-native objects. It preserves graph metadata, projection, candidate roots, shift graphs/deltas, answer, difficulty and verification in evaluator-only fields; simulator and evaluation schedule are separate from model input.
- UserIntentBench README states that research tasks include hidden answers and should not be used for training when evaluating on these tasks. UIIB therefore keeps ground truth outside `input`; the evaluation runner must enforce this boundary.

## Sample record identifiers

- ThoughtTrace: `user1_task1_conversation1`; normalized record `thoughttrace:user1_task1_conversation1:742380c32d48`.
- WildChat: `34f1581760df304d539e2fe4653b40d3`; normalized record `wildchat:34f1581760df304d539e2fe4653b40d3:b7152cdd7e38`.
- IntentGrasp: no normalized record; ingestion blocked by CC BY-NC-SA 4.0 confirmation gate.
- UserIntentBench: `latent-companies-and-products-0ee2aba6--v3-shifting`; normalized record `userintentbench:latent-companies-and-products-0ee2aba6--v3-shifting:91831ebc7ce4`.

## Access and rights findings

- Hugging Face authentication was active as `@guptavineet116` with `read-repos` and `jobs` scopes. Hugging Face remote compute returned HTTP 402 Payment Required. GitHub Actions was used as the remote compute environment instead.
- WildChat's ODC-By licence covers database rights, not necessarily individual conversation contents. The adapter emits only message roles, message lengths and non-linkable metadata; no user/assistant text is redistributed.
- IntentGrasp's CC BY-NC-SA condition is enforced by the adapter and ingestion script. No sample is exported until the intended use is explicitly confirmed as non-commercial.
- UserIntentBench licence resolution is per task and per asset. The selected sample is a research_text task with a manifest entry of CC BY 4.0; no image bytes are copied. Coding tasks and bundled images require separate rights handling.
- ThoughtTrace and WildChat file SHA-256 values above are Hub LFS metadata checksums; full source shards were not downloaded and re-hashed locally. UserIntentBench selected task and manifest SHA-256 values were computed from the exact bytes fetched remotely.
- Every normalized record also carries a canonical-JSON SHA-256 of its parsed source record; this is distinct from the source file byte checksum.

## Remaining before full integration

1. Confirm whether the intended IntentGrasp use is non-commercial under CC BY-NC-SA 4.0 before exporting a sample.
2. Audit UserIntentBench upstream evaluation harness, task-generation code, simulator and judge parity; the canonical task files and README have been inspected, but the harness repository has not.
3. Complete asset-level rights review before copying or redistributing any UserIntentBench image. The adapter currently preserves references only.
4. Review broader privacy/data-protection obligations for all source datasets.
5. Keep original source files read-only and normalized outputs separate.
