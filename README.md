# UIIB — Unified Intent Interpretation Benchmark

UIIB is an open, provenance-preserving benchmark and tooling project for studying how AI systems interpret user intent, including ambiguity, underspecification, implicit constraints, context dependence, and intent change.

## Project status

**Status: adapter implementation in progress.** The repository contains four source adapter modules, a versioned normalized-record schema, field-level mapping-loss reports, JSON/JSONL/Parquet readers, fixture tests, and a GitHub Actions test workflow. The adapters are not yet validated against pinned full source releases; upstream evaluation/judge parity and full corpus ingestion remain pending.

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
adapters/      Source-specific ingestion adapters
data/          Manifests and instructions; no third-party data bundled
docs/          Architecture, provenance, licensing, and evaluation notes
tests/         Contract and regression tests
```

## Initial record contract

See [schemas/uiib-record.schema.json](schemas/uiib-record.schema.json). The contract separates:

- **Input:** source text and available conversational context.
- **Interpretation:** one or more candidate intents, with uncertainty and evidence.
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
uiib adapt thoughttrace path/to/ThoughtTrace.jsonl --output build/thoughttrace.uiib.jsonl --revision b21f76dbcb13d3280257d83dcb57605120ccbe99

# WildChat Parquet shard; review individual content rights before exporting
uiib adapt wildchat path/to/train-00000-of-00086.parquet --output build/wildchat.uiib.jsonl --revision c827c6d --content-rights-reviewed

# IntentGrasp Parquet; CC BY-NC-SA requires non-commercial-use confirmation
uiib adapt intentgrasp path/to/train.parquet --output build/intentgrasp.uiib.jsonl --revision f8d0bdf --non-commercial-use-confirmed

# UserIntentBench JSON/JSONL with per-task manifest joins
uiib adapt userintentbench path/to/instances.jsonl --manifest path/to/manifest.json --output build/userintentbench.uiib.jsonl --revision e318dd0f38661649008bd041f24e0cf358bf18ee
```

## Data and licensing policy

No upstream dataset records are included in this repository. The CLI computes a byte-level SHA-256 for each input file and stores it with the source revision on normalized records. Parquet ingestion requires the optional pyarrow dependency. Before importing or redistributing any source material, record the exact source URL, revision or release, retrieval date, file-level licence evidence, attribution requirements, and permitted operations. A repository-level licence does not override upstream dataset terms.

See [docs/source-and-licensing-policy.md](docs/source-and-licensing-policy.md), [docs/adapter-mappings.md](docs/adapter-mappings.md), and [docs/source-lock.md](docs/source-lock.md).

## Contribution principle

Preserve raw source data as immutable inputs. Store normalized records and transformation reports separately. Every transformation must be deterministic where possible and traceable to a source revision and adapter version.
