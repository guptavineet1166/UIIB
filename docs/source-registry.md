# Source registry and audit status

Status reflects evidence retrieved from immutable Hugging Face revisions and the successful GitHub Actions ingestion run. Adapter code is not equivalent to full-corpus integration or complete legal clearance.

| Resource | Canonical source | Inspected sample | Sample ingestion | Source / licence status | Adapter status |
|---|---|---|---|---|---|
| ThoughtTrace | [SCAI-JHU/ThoughtTrace](https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace) | `user1_task1_conversation1` from `default/train`, viewer row 0 | 1 normalized record committed; user messages and self-reported reasons mapped; survey answers excluded | Dataset card declares CC BY 4.0. Full source file not downloaded; upstream LFS SHA-256 metadata recorded. Licence status remains unverified pending broader privacy/data-protection review. | Adapter implemented and sample-validated. |
| WildChat-4.8M | [allenai/WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) | `34f1581760df304d539e2fe4653b40d3` from `default/train`, viewer row 0 | 1 metadata-only record committed; roles, message lengths and non-linkable metadata retained; conversation text omitted | ODC-By 1.0 covers database rights, not necessarily individual conversation contents. Full Parquet shard not downloaded; upstream LFS SHA-256 metadata recorded. | Adapter implemented and sample-validated in metadata-only mode. |
| IntentGrasp | [yuweiyin/IntentGrasp](https://huggingface.co/datasets/yuweiyin/IntentGrasp) | Pinned repository metadata and file inventory inspected; no row exported | 0 normalized records; ingestion blocked | CC BY-NC-SA 4.0; intended non-commercial use has not been confirmed. 49 upstream corpus licences still require review. | Adapter implemented and fixture-tested; live sample pending confirmation. |
| UserIntentBench | [UserIntentBench/UserIntentBench](https://huggingface.co/datasets/UserIntentBench/UserIntentBench) | Canonical `manifest.json` plus all 256 `instances/*.json` files inspected at revision `3089d8e3c5725e1883426e2a6fbf3304746334ad` | 1 research-text sample committed with its graph, shift schedule, evaluator metadata and per-task licence provenance | Manifest contains 256 tasks: 92 research_text, 71 research_multimodal, 93 coding. Research tasks are CC BY 4.0; coding tasks are CC BY-NC-SA 4.0. Image assets retain source-specific rights. | Graph-aware adapter implemented; full oracle graph, projections, candidate roots, shifts, hidden answer, simulator and evaluation schedule are separated from model-facing input. |

## Sample ingestion evidence

- GitHub Actions ingestion and validation run: [run #121](https://github.com/guptavineet1166/UIIB/actions/runs/50774748169).
- Three normalized sample records are committed under `data/samples/`: one ThoughtTrace, one WildChat metadata-only, and one UserIntentBench research_text task.
- IntentGrasp remains blocked by its non-commercial licence condition; no user confirmation has been supplied.
- The ingestion manifest records immutable revisions, source paths, source checksums, canonical record hashes, per-task licence evidence and mapping reports.
- The remote inspection report is [huggingface-source-inspection.json](../reports/huggingface-source-inspection.json). It inventories 1,204 UserIntentBench repository files: 256 canonical instance JSON files, 944 image files and 4 top-level files. All 256 canonical instance JSON files were structurally inspected; 0 pending and 0 file-inspection errors.
- No full upstream corpus or image bytes were copied into UIIB. UserIntentBench task and manifest file-byte SHA-256 values were computed in the remote runner for the selected sample; ThoughtTrace and WildChat shard checksums are upstream LFS metadata values.

## Fixed-denominator status

Accounting unit: the four named source resources.

- Total source resources: 4
- Sources with normalized sample committed: 3
- Sources blocked by unresolved licence/use confirmation: 1 (IntentGrasp)
- UserIntentBench canonical task files inspected: 256 / 256
- UserIntentBench task files pending inspection: 0
- UserIntentBench graph-aware adapter: implemented and fixture-tested
- Full-corpus integrations completed: 0 / 4

Pending: IntentGrasp non-commercial-use confirmation; upstream evaluator/judge and harness parity audit; complete per-asset rights review for UserIntentBench images; broader privacy review; and any full-corpus ingestion.

Do not interpret the three sample records as full dataset integration or benchmark parity.
