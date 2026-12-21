# Source adapter mappings and loss accounting

## Contract

Adapters are deterministic transformations of parsed source records. They do not edit, filter, overwrite, or redistribute upstream files. Each output carries the source record identifier, source URI, immutable revision supplied by the caller, source file path and byte-level SHA-256 (when produced through the CLI), licence state, canonical-JSON record SHA-256, and a machine-readable mapping report. The canonical hash is not a byte-level source-file checksum.

Raw source objects are excluded from normalized output by default. Including a raw source object requires both a verified licence state and an explicit privacy-review decision. Any source whose declared licence includes NC also requires an explicit confirmation that the intended use is non-commercial; the CLI enforces this before writing output. Keep upstream files immutable and separately compute byte-level file checksums.

## Adapter mappings

| Source | Normalized input | Gold interpretation mapping | Preserved / unmapped |
|---|---|---|---|
| ThoughtTrace | User message text and ordered message objects | Each self-reported message-level reason becomes a self-reported-reason interpretation with label and evidence path | Message reactions remain inside source-native message objects and are not intent labels. Task summary/expectation remain context. Survey and model/session fields are retained in provenance metadata. |
| WildChat | Full mode: user turns and ordered utterance objects. Metadata-only mode: role, message length, timestamp/turn/language metadata. | None. The inspected schema supplies no gold intent annotation; empty interpretations are deliberate. | Hashed IP, state/country and request headers are excluded. Metadata-only mode also excludes all conversation text and requires no individual-content rights assertion; full-content mode requires explicit content-rights review because ODC-By covers the database, not necessarily individual contents. |
| IntentGrasp | Question text, context and options | Every answer_intent becomes a gold intent; answer_index and all options are retained | Metadata includes original task/split, text form, synthetic/sensitive flags and domain/topic. Multiple correct answers are supported. |
| UserIntentBench | Initial visible prompt | None yet. Graph nodes and hidden oracle intent are not flattened into generic labels. | Oracle graph, projections, candidate roots, scheduled shifts, simulator, difficulty, evidence, generation provenance and image assets remain source-native. Graph/image mapping is pending. |

## Semantic boundaries

- An observed user message is not itself a gold intent.
- ThoughtTrace reasons are self-reported explanations; reactions are feedback about assistant responses.
- WildChat is interaction data, not an annotated intent-classification set.
- IntentGrasp is multiple-choice intent QA; multiple correct answers are valid.
- UserIntentBench encodes structured latent intent and scheduled intent changes. A graph-aware schema is required before these are normalized as UIIB interpretations.

## Licence handling

Licence identifiers default to unverified or unknown. The caller must supply a pinned source revision and licence state. UserIntentBench requires the per-task manifest entry; repository-wide licence badges are insufficient. The adapters do not grant rights to copy or redistribute content. IntentGrasp and UserIntentBench coding-track records under CC BY-NC-SA require non-commercial-use confirmation; WildChat's ODC-By database licence does not by itself clear rights in individual conversation contents.

## Remaining validation

Fixture tests are implemented. Two pinned viewer-row samples are committed (ThoughtTrace and WildChat metadata-only). IntentGrasp remains blocked pending explicit non-commercial-use confirmation. Full integration still requires canonical source-file ingestion, local byte-level checksum verification, complete file inventories, upstream validation/task-generation/evaluation/judge inspection, privacy/licence review, and UserIntentBench graph/image mapping.
