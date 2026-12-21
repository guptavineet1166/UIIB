# UIIB — Unified Intent Interpretation Benchmark

UIIB is an open, provenance-preserving benchmark and tooling project for studying how AI systems interpret user intent, including ambiguity, underspecification, implicit constraints, context dependence, and intent change.

## Project status

**Status: four adapter modules implemented; three pinned sample records ingested.** ThoughtTrace has one normalized sample; WildChat has one metadata-only sample; UserIntentBench has one graph-aware research_text sample. IntentGrasp remains blocked pending non-commercial-use confirmation under CC BY-NC-SA 4.0. All 256 canonical UserIntentBench task JSON files have been structurally inspected. Full corpus ingestion and upstream evaluation/judge parity remain pending.

Do not treat adapter code as proof of full dataset integration or redistribution rights.

## Objectives

1. Establish a common, versioned representation for intent-bearing examples.
2. Preserve each source record, source label, source identifier, licence, and provenance.
3. Build source-specific adapters without modifying upstream records.
4. Make mapping loss, missing fields, and transformation decisions inspectable.
5. Evaluate intent interpretation with reproducible metrics and documented judge implementations.
6. Respect source-level licences, attribution, privacy, and redistribution restrictions.

## Repository layout

```text
schemas/       Versioned JSON Schemas for normalized records
src/uiib/      Validation, source readers, and transformation utilities
scripts/       Pinned sample-ingestion workflow\nadapters/      Source-specific ingestion adapters
data/          Manifests and instructions; no third-party data bundled
docs/          Architecture, provenance, licensing, and evaluation notes
tests/         Contract and regression tests
```

## Initial record contract

See [schemas/uiib-record.schema.json](schemas/uiib-record.schema.json). The contract separates:

- **Input:** source text and available conversational context.
- **Interpretation:** one or more candidate intents, with uncertainty and evidence.
- **Ground truth:** structured intent graph, candidate roots, hidden answer, and scheduled intent shifts, kept separate from model-facing input.
- **Evaluation:** simulator and evaluation schedule, kept separate from model-facing input.
- **Provenance:** source dataset, source record identifier, revision, licence, and source-specific metadata.
- **Transformation:** adapter/version and explicit mapping notes.

The schema is an initial interoperability contract, not a claim that all source datasets can be mapped without loss.

## Development

Python 3.10+ is the initial target.

```bash
python -m pip install -e ".[dev,parquet]"
pytest
uiib validate path/to/records.jsonl

# ThoughtTrace JSONL
uiib adapt thoughttrace path/to/ThoughtTrace.jsonl --output build/thoughttrace.uiib.jsonl --revision 0420f3d8499e477098aac7771fe9c066f2340fb3

# WildChat Parquet shard; review individual content rights before exporting
uiib adapt wildchat path/to/train-00000-of-00086.parquet --output build/wildchat.uiib.jsonl --revision c827c6df8fcf008219ffaffa4d1dd77491099367 --content-rights-reviewed

# IntentGrasp Parquet; CC BY-NC-SA requires non-commercial-use confirmation
uiib adapt intentgrasp path/to/train.parquet --output build/intentgrasp.uiib.jsonl --revision f8d0bdf586aeb64bf9309e6cf3ea3d0bd4b617e6 --non-commercial-use-confirmed

# UserIntentBench JSON/JSONL with per-task manifest joins
uiib adapt userintentbench path/to/instances.jsonl --manifest path/to/manifest.json --output build/userintentbench.uiib.jsonl --revision 3089d8e3c5725e1883426e2a6fbf3304746334ad
```

## Pinned sample ingestion\n\nRun `python scripts/ingest_samples.py --output-dir data/samples` to reproduce the three currently permitted sample exports. IntentGrasp is skipped by default; pass `--non-commercial-use-confirmed` only after confirming the intended use complies with CC BY-NC-SA 4.0. UserIntentBench sample retrieval uses the pinned canonical JSON instance and per-task manifest. See [data/samples/README.md](data/samples/README.md) and [docs/source-lock.md](docs/source-lock.md).\n\n## Data and licensing policy

No full upstream source files or raw source records are included. `data/samples/` contains three normalized, pinned sample records and an ingestion ledger. ThoughtTrace includes one attributed CC BY 4.0 normalized example; WildChat is metadata-only and excludes conversation text. The sample workflow records upstream LFS SHA-256 metadata; it does not download or locally re-hash full source shards. The CLI computes a byte-level SHA-256 for any local input file it ingests. Parquet ingestion requires the optional pyarrow dependency. Before importing or redistributing any source material, record the exact source URL, revision or release, retrieval date, file-level licence evidence, attribution requirements, and permitted operations. A repository-level licence does not override upstream dataset terms.

See [docs/source-and-licensing-policy.md](docs/source-and-licensing-policy.md), [docs/adapter-mappings.md](docs/adapter-mappings.md), and [docs/source-lock.md](docs/source-lock.md).

## Contribution principle

Preserve raw source data as immutable inputs. Store normalized records and transformation reports separately. Every transformation must be deterministic where possible and traceable to a source revision and adapter version.
