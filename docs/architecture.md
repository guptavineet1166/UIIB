# Architecture and invariants

## Pipeline

1. **Acquire** source data under its original terms; pin dataset revision and file identity.
2. **Inventory** source files, formats, schemas, annotation fields, scripts, metrics, licences, and provenance.
3. **Preserve** original records unchanged. Store checksums and retrieval metadata.
4. **Adapt** source records into the UIIB envelope. Never silently replace source labels with inferred labels.
5. **Validate** structural conformance and source-specific invariants.
6. **Report** mapping coverage, unmapped fields, semantic loss, exclusions, and licence constraints.
7. **Evaluate** with pinned model, prompt, judge, metric, and test-set versions.

## Non-negotiable invariants

- Raw source records are immutable.
- Every normalized record has traceable source provenance.
- Source-native labels and identifiers are retained.
- Unknown licence status is not treated as permission to redistribute.
- Missing values are not fabricated.
- Many-to-one or one-to-many mappings are documented.
- Evaluation outputs include metric definitions and implementation versions.
- A successful schema validation proves structure only, not semantic correctness.

## Planned modules

- `adapters/`: source-specific readers and mappers.
- `src/uiib/`: shared record model, validation, provenance, and reporting.
- `schemas/`: versioned JSON Schemas.
- `tests/`: schema, adapter, invariance, and regression tests.
