# Source registry and audit status

Status reflects source evidence retrieved in this audit and the small-sample ingestion run. Adapter code is not equivalent to complete source integration or legal clearance.

| Resource | Canonical source | Sample record inspected | Sample ingestion | Source / licence status | Adapter status |
|---|---|---|---|---|---|
| ThoughtTrace | [SCAI-JHU/ThoughtTrace](https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace) | `user1_task1_conversation1` from `default/train`, viewer row 0 | 1 normalized record committed; conversation and self-reported reasons mapped; survey answers excluded | Dataset card declares CC BY 4.0. Full source file not downloaded; LFS SHA-256 metadata recorded. | Adapter implemented and sample-validated. Upstream filter notebook inspected; dedicated evaluator not found in inspected tree. |
| WildChat | [allenai/WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) | `34f1581760df304d539e2fe4653b40d3` from `default/train`, viewer row 0 | 1 metadata-only record committed; roles, message lengths and non-linkable metadata retained; conversation text omitted | ODC-By 1.0 covers database rights, not necessarily individual conversation contents. Full Parquet shard not downloaded; LFS SHA-256 metadata recorded. | Adapter implemented and sample-validated in metadata-only mode. Upstream processing/evaluation code still requires inspection. |
| IntentGrasp | [yuweiyin/IntentGrasp](https://huggingface.co/datasets/yuweiyin/IntentGrasp) | `atis--train--0` from `all/train`, viewer row 0 | 0 normalized records exported; one source row inspected and recorded as blocked | CC BY-NC-SA 4.0; non-commercial-use confirmation not supplied. File checksum is upstream LFS metadata. 49 upstream corpus licences remain to audit. | Adapter implemented and fixture-tested; live source sample pending licence confirmation. |
| UserIntentBench | [JingmingChen/UserIntentBench](https://huggingface.co/datasets/JingmingChen/UserIntentBench) | No canonical instance row retrieved; only indexed README and file-list metadata inspected | 0 records | Pinned release commit known (`e318dd0f38661649008bd041f24e0cf358bf18ee`), but connected HF account received not-found/private from dataset metadata and HTTP 401 from rows/raw-file endpoints. Per-task and per-asset licences. | Prompt-only adapter remains conservative. Graph-aware mapping is not complete; canonical task JSON and manifest are required. |

## Sample ingestion evidence

- Workflow: [GitHub Actions run #90](https://github.com/guptavineet1166/UIIB/actions/runs/50761074130).
- Test suite: 13 passed; Python compilation, CLI and adapter import checks passed.
- Sample ingestion wrote 2 normalized records; UIIB JSONL validation passed; outputs and ingestion manifest were committed to `data/samples/`.
- Exact pinned revisions, file paths, upstream LFS checksums, sample record IDs, canonical record hashes and mapping reports are in [source-lock.md](source-lock.md) and `data/samples/ingestion-manifest.json`.
- No full upstream source file was copied. The source-file SHA-256 values are Hub LFS metadata, not locally recomputed hashes of downloaded files.

## Fixed-denominator status

Accounting unit: the four named source resources.

- Total: 4
- Source rows/previews inspected: 3
- Normalized sample records committed: 2
- Source sample blocked by licence confirmation: 1 (IntentGrasp)
- Canonical UserIntentBench task records retrieved: 0
- Graph-aware UserIntentBench integration completed: 0
- Fully audited, full-corpus integrations: 0

Pending: IntentGrasp non-commercial-use confirmation; UserIntentBench manifest and canonical instance access; graph schema and image/shift mapping; upstream evaluator/judge audits; full source shard byte verification; privacy/licence review at the source-file and asset level.

Do not interpret the two sample records as full dataset integration.
