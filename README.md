# UIIB — Unified Intent Interpretation Benchmark

UIIB is an open, provenance-preserving benchmark and tooling project for studying how AI systems interpret user intent, including ambiguity, underspecification, implicit constraints, context dependence, and intent change.

## Project status

**Status: repository scaffold.** This repository currently defines the project direction and an initial record contract. Source-resource ingestion, dataset adapters, annotation harmonization, evaluation implementations, and empirical benchmark results are not yet implemented.

Do not treat planned integrations as completed integrations.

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
src/uiib/      Validation and transformation utilities
adapters/      Source-specific ingestion adapters (planned)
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
python -m pip install -e ".[dev]"
pytest
uiib validate path/to/records.jsonl
```

## Data and licensing policy

No upstream dataset records are included in this repository at scaffold stage. Before importing or redistributing any source material, record the exact source URL, revision or release, retrieval date, file-level licence evidence, attribution requirements, and permitted operations. A repository-level licence does not override upstream dataset terms.

See [docs/source-and-licensing-policy.md](docs/source-and-licensing-policy.md).

## Contribution principle

Preserve raw source data as immutable inputs. Store normalized records and transformation reports separately. Every transformation must be deterministic where possible and traceable to a source revision and adapter version.
