# Source adapter mappings and loss accounting

## Contract

Adapters are deterministic transformations of parsed source records. They do not edit, filter, overwrite, or redistribute upstream files. Each output carries the source record identifier, source URI, immutable revision supplied by the caller, licence state, canonical-JSON SHA-256, and a machine-readable mapping report. The canonical hash is **not** a byte-level source-file checksum.

Raw source objects are excluded from normalized output by default. Set `include_source_record=True` only for a local, access-controlled workflow whose source terms and privacy review permit retaining the raw object in the derived output. Keep the original source files immutable and separately checksummed at file level.

## Adapters

| Source | Normalized input | Gold interpretation mapping | Preserved-only / intentionally unmapped |
|---|---|---|---|
| ThoughtTrace | User message text plus ordered conversation | Each self-reported message-level `reasons[*]` item becomes a `self_reported_reason`; label and evidence path retained | Assistant `reactions`, survey/demographic data, model/session metadata. Task summary and expectation remain context, not gold labels. |
| WildChat | User turns plus ordered conversation | None: inspected schema has no gold intent annotation | Moderation arrays, redaction flags, location, hashed IP, headers, model/time/turn/language. Sensitive metadata should be excluded from public exports. |
| IntentGrasp | Question text with context and options retained separately | Every `answer_intent` item maps to a gold intent; `answer_index` and complete options retained | Full source metadata, including original task/split, text form, synthetic/sensitive flags and domain/topic. |
| UserIntentBench | Initial visible prompt | None yet: graph nodes and hidden oracle intent are not flattened into generic labels | Oracle graph, projections, candidate roots, scheduled shifts, simulator, difficulty, evidence URLs, generation provenance and image assets. |

## Important semantic boundaries

- An observed user message is not itself a gold intent.
- ThoughtTrace reasons are self-reported explanations; reactions are feedback about assistant responses.
- WildChat is conversational interaction data, not an annotated intent classification set.
- IntentGrasp is a multiple-choice intent QA benchmark; multiple correct answers are valid.
- UserIntentBench encodes latent/structured intent and scheduled intent changes. A graph-aware schema is required before normalizing these as UIIB interpretations.

## Licence handling

Licence identifiers default to `unverified` or `unknown`. The caller must supply the pinned source revision and licence state. UserIntentBench must pass the per-task manifest entry; repository-level tags are insufficient. The adapters do not grant rights to copy or redistribute any content.

## Remaining validation work

The adapters have fixture tests. Before declaring a source integration complete, run them against pinned upstream samples, compute byte-level checksums for each source file, inventory the complete corpus, inspect upstream validation/task-generation/evaluation code, and test image/graph handling against the official benchmark harness.
