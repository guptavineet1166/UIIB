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
| UserIntentBench | Initial prompt plus initial image references; setting/domain/track remain metadata | No generic flat label. The typed oracle graph is mapped to evaluator-only ground truth: entities → nodes, predicates → edges, with source-native node/edge objects preserved. | Projection, candidate roots, hidden answer, shift schedules and post-shift graphs/deltas, difficulty and verification remain structured evaluator-only fields. Simulator and evaluation schedule are separate from model input. Image references are preserved; image bytes are not copied. |

## Semantic boundaries

- An observed user message is not itself a gold intent.
- ThoughtTrace reasons are self-reported explanations; reactions are feedback about assistant responses.
- WildChat is interaction data, not an annotated intent-classification set.
- IntentGrasp is multiple-choice intent QA; multiple correct answers are valid.
- UserIntentBench encodes structured latent intent and scheduled intent changes. The UIIB graph extension preserves typed entities, predicates, projections, candidate roots, shift deltas and evaluator metadata without flattening them into generic labels. Hidden oracle fields are outside model-facing input. The benchmark README warns that research tasks contain hidden answers and must not be used for training when evaluating on those tasks.

## Licence handling

Licence identifiers default to unverified or unknown. The caller must supply a pinned source revision and licence state. UserIntentBench requires the per-task manifest entry; repository-wide licence badges are insufficient. The adapters do not grant rights to copy or redistribute content. IntentGrasp and UserIntentBench coding-track records under CC BY-NC-SA require non-commercial-use confirmation; WildChat's ODC-By database licence does not by itself clear rights in individual conversation contents.

## UserIntentBench canonical mapping details

The canonical repository is `UserIntentBench/UserIntentBench`, pinned at `3089d8e3c5725e1883426e2a6fbf3304746334ad`. Its manifest contains 256 tasks: 92 research_text, 71 research_multimodal and 93 coding. All 256 canonical instance JSON files were structurally inspected. The repository README identifies the JSON instances and images as canonical; `tasks.parquet` is a derived browsing view.

| Source path | UIIB target | Treatment |
|---|---|---|
| `initial_prompt` | `input.text` | Model-facing input |
| `initial_images[*]` | `input.images` | References and role metadata only; no image bytes |
| `oracle_graph.root_id/domain/entities/predicates/metadata` | `ground_truth.intent_graph` | Typed nodes and edges; nested source objects preserved |
| `projection` | `ground_truth.projection` | Evaluator-only visibility annotation |
| `candidate_roots` | `ground_truth.candidate_roots` | Evaluator-only ambiguity alternatives |
| `shifts[*]` | `ground_truth.shifts` | Post-shift graph, delta, projection, trigger and redirect message preserved |
| `answer` | `ground_truth.answer` | Hidden answer; never model input |
| `difficulty/verification` | `ground_truth.difficulty/verification` | Evaluator metadata |
| `simulator` | `evaluation.simulator` | Evaluation-only configuration |
| `eval_schedule` | `evaluation.schedule` | Evaluation-only schedule |
| `provenance` | `provenance.source_metadata.task_provenance` | Generator/oracle provenance |

The adapter requires an exact manifest join by `instance_id` and takes the per-task licence from the manifest. Research tracks are CC BY 4.0; coding tasks are CC BY-NC-SA 4.0. It does not infer rights from repository-wide licence tags. The selected sample is a non-multimodal research_text task with no image assets.

## Remaining validation

Three pinned normalized sample records are committed: ThoughtTrace, WildChat metadata-only, and one UserIntentBench research_text task. The UserIntentBench adapter is graph-aware and fixture-tested. IntentGrasp remains blocked pending explicit non-commercial-use confirmation. Full-corpus integration, upstream validation/task-generation/evaluation/judge inspection, broader privacy review and per-asset rights review remain pending.
