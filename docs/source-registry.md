# Source registry and audit status

Status reflects evidence inspected during the current repository audit. "Adapter implemented" means code exists; it does not mean full corpus ingestion, upstream validation parity, or rights to redistribute source data have been established.

| Resource | Canonical data source | Observed format / scope | Source records inspected this audit | Upstream code inspected | Licence evidence inspected | Adapter |
|---|---|---|---:|---|---|---|
| ThoughtTrace | [SCAI-JHU/ThoughtTrace](https://huggingface.co/datasets/SCAI-JHU/ThoughtTrace); [project repo](https://github.com/thoughttrace-project/ThoughtTrace) | JSONL; conversation objects with messages, reasons, reactions, survey answers, task summary/expectation | 1 notebook example plus dataset viewer preview inspected | README, filter notebook inspected; no dedicated evaluator found in inspected tree | Canonical source confirmed as SCAI-JHU/ThoughtTrace; pinned data revision and file SHA-256 recorded in source-lock.md | Implemented; live corpus test pending |
| WildChat | [allenai/WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) | Parquet; viewer reports train split with 3,199,860 rows and conversation/moderation/metadata columns | 1 viewer row inspected; binary Parquet shard not parsed in this audit | Upstream processing/evaluation code not inspected in this audit | Dataset card declares ODC-By; database licence does not itself settle rights in every contained item | Implemented; Parquet test pending |
| IntentGrasp | [yuweiyin/IntentGrasp](https://huggingface.co/datasets/yuweiyin/IntentGrasp); [upstream repo link in card](https://github.com/YuweiYin/IntentGrasp) | Parquet and JSONL; all train/test and gem test configurations; structured context/question/options/answer arrays | Field schema and preview inspected; no raw Parquet shard parsed in this audit | HF commit diff for run_data_loader.py inspected (schema/type assertions and answer/options alignment); evaluator/judge code remains uninspected | Dataset card declares CC BY-NC-SA 4.0; non-commercial/share-alike restrictions and 49 upstream source licences require review | Implemented; live corpus test pending |
| UserIntentBench | [Hugging Face dataset](https://huggingface.co/datasets/JingmingChen/UserIntentBench); [upstream repo named in card](https://github.com/jingmingjackchen/UserIntentBench) | 256 tasks: canonical per-instance JSON, manifest, Parquet browsing view, images; per-track and per-asset licence distinctions | README task schema and manifest/licence description inspected; no canonical instance JSON or manifest row parsed in this audit | Upstream GitHub tree unavailable through current GitHub connection; harness code not inspected | README states research tasks CC BY 4.0, coding tasks CC BY-NC-SA 4.0; image rights vary by source | Conservative prompt-only adapter implemented; graph/image mapping pending |

See [source-lock.md](source-lock.md) for pinned revisions, the ThoughtTrace byte checksum, and source-specific licence caveats. The CLI computes a byte-level SHA-256 for each ingested source file and stores it on each normalized record.\n\n## Current adapter contract

- Source files remain read-only. Adapters accept parsed records and return new objects.
- Each output carries source name, record identifier, source URI, caller-supplied immutable revision, licence status, canonical-JSON SHA-256 and field-level mapping report.
- Canonical JSON hash is not a byte-level source file checksum.
- Raw source objects are omitted by default. `include_source_record=True` is opt-in and must only be used after rights and privacy review.
- Unknown or unverified licences are never upgraded automatically.
- UserIntentBench licence must be supplied from the per-task manifest; a repository-wide badge is insufficient.

## Fixed-denominator status

Accounting unit: four named source resources (one adapter and one source audit per resource).

- Total: 4
- Adapter code created: 4
- Source records/previews inspected: 3 of 4 resources; canonical raw JSON/JSONL or Parquet records parsed locally: 0
- Fully audited and live-tested integrations: 0
- Pending: four live-source adapter tests; source revision and byte checksum pinning; full file inventory; upstream validation/task-generation/evaluator/judge audit; privacy/licence review; UserIntentBench graph and image mapping.

Do not interpret adapter-code completion as benchmark-data integration completion.
