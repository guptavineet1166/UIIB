# Source registry and audit status

This is a tracking template, not a declaration that source integration is complete.

| Resource | Canonical source | Data format / revision | Records inspected | Code inspected | Licence scope verified | Adapter status |
|---|---|---|---:|---|---|---|
| ThoughtTrace | TBD: pin canonical repository and dataset revision | TBD | 0 in this repository | 0 in this repository | No | Not implemented |
| WildChat | TBD: pin canonical dataset and release | TBD | 0 in this repository | 0 in this repository | No | Not implemented |
| IntentGrasp | TBD: pin canonical repository and dataset revision | TBD | 0 in this repository | 0 in this repository | No | Not implemented |
| UserIntentBench | TBD: resolve canonical source and access | TBD | 0 in this repository | 0 in this repository | No | Not implemented |

## Audit checklist per resource

- [ ] Confirm canonical project identity and maintainers.
- [ ] Pin repository commit and dataset revision.
- [ ] Inventory all JSON, JSONL, Parquet, and other data files.
- [ ] Inspect actual records and nested field distributions.
- [ ] Inspect schemas, validation code, annotation scripts, task generation, metrics, and judges.
- [ ] Trace each data file to its licence and upstream provenance.
- [ ] Build a source-to-UIIB field mapping with explicit loss accounting.
- [ ] Add adapter tests and source-specific invariant tests.
- [ ] Record total / inspected / pending counts.

Do not mark an item complete based on a README description or a search-result excerpt alone.
