# CAD analyzer architecture (proposal)

## Ownership

The analyzer is a reusable Python tool, initially targeting SolidCraft. Actual design research and translation trajectories are external consumers. It does not depend on Forge for normal analysis. Use tool.cad.reference for versioned command contracts, docker.cad.solidcraft for the runtime, and lib.py.cad.verification for downstream geometric equivalence. MCP may consume the analyzer later, not duplicate it.

## Data flow

Native document or captured responses -> engine adapter -> normalized design snapshot -> analysis and revision diff -> rules -> JSON and Markdown reports.

Keep immutable raw evidence and provenance (engine version, input hash, capture scope, command, response and omissions). Normalized facts refer back to evidence. Derived conclusions and optional recommendations carry rule identifiers, confidence and supporting evidence. Missing information is unknown, not an empty or negative fact.

## Incremental design

Support explicit ordered checkpoints first; a revision can add, remove, reorder, rename, suppress or edit features, parameters and occurrences. Feature timeline order is not user edit chronology. Match stable native identity within a document only after qualification; otherwise report ambiguous matches rather than guessing. Preserve parent revision, source digest and coverage. Reuse unchanged evidence only where validity is established. Live monitoring is conditional on a supported read-only interface and change detection contract.

## Modeling hints

Initial rules investigate repeated cuts / regular holes, repeated dimensions, sketch constraints and feature errors. A geometric pattern is not automatically a valid native feature pattern. Hints must cite the affected entities and explain limitations; no automatic edits. Export machine-readable analysis for an agent translating to Forge; verify any candidate through the existing verification owner.

## Package layout

- `src/cad_analyzer/adapters/`: engine access, normalization and native image capture.
- `src/cad_analyzer/model.py`: snapshot utilities.
- `src/cad_analyzer/analysis/`: comparison, assembly inventory, patterns, recognition and rules; no presentation or engine execution.
- `src/cad_analyzer/reporting/`: evidence files, construction guide, context, SVG sketches, Markdown and portable archives.
- `src/cad_analyzer/pages/`: Hugo source presentation and timeline Markdown.
- `src/cad_analyzer/site/`: packaged Hugo configuration, layouts and CSS.
- `src/cad_analyzer/project.py`: saved-design orchestration.
- `src/cad_analyzer/cli.py`: command-line entry point.
- `modules/ci/`: repository-only acceptance and runtime setup; excluded from the wheel.
- `tests/unit/`, `tests/integration/`, `tests/fixtures/`: offline tests, native acceptance, evidence and expectations.

Existing flat imports remain direct compatibility exports for now, not implementation copies or additional execution layers. New code imports the actual owner. Remove compatibility exports only with coordinated consumer migration.

## Saved-design projects (phase 1)

The project layer discovers owners under analysis/, captures .sc inputs, compares only explicitly numbered revision folders and renders native previews. It delegates Markdown content and downloadable evidence to reporting and Pages modules using the shipped Hugo/Hextra shell. It is not a second CAD engine or a generic CAD CI scheduler. The smoke consumer stages independent native fixture outputs and invokes the same project CLI. The CI artifact and separate Pages deployment keep CAD execution independent of publication. Full rebuilds are intentional for initial qualification; incremental caching and external consumer integration follow. Live session observation is phase 2.

## Public package and simple consumer boundary

The exported cad-analyzer distribution (import cad_analyzer) uses the standard root pyproject.toml, src/cad_analyzer/ and tests/ layout. Unlike Forge, this repository primarily owns one Python tool, so a cadlib/ wrapper adds no useful ownership boundary. Internal qualification and release tools belong under modules/ where needed. Do not include internal tools in the public wheel. Qualify the wheel from an isolated consumer, not a source-tree import.

The copy-ready external project is owned by template.cad.analysis-project. It uses saved model.sc or numbered revisions/*.sc, optional analysis.yml enabled flags, the pinned analyzer dependency and offline Hugo/Hextra presentation. The user explicitly chose no SCons and no elaborate incremental build/cache infrastructure. The analyzer provides reusable domain stages but does not schedule generic builds. Do not require per-checkpoint CI configuration.

Prioritize real-design interpretation, reliable feature/dependency relationships, parameter and sketch analysis, assembly semantics, evidence-backed modeling recommendations and Forge translation guidance. Keep live monitoring deferred. No unsupported inference should be represented as fact.

## Reconstruction dossier

Generate a standalone design-context.md directly from the normalized snapshot. Preserve exact native feature definitions, inputs, selectors, order and omissions; separate sketch-local and world frames; include native parameters, assembly placement and final measurements. The website links both rendered context and the downloadable text. The context does not invoke AI or emit guessed Forge code. The goal is to enable a separate human or AI consumer to reconstruct a design with the target API documentation, followed by independent verification. Generic derived relationships and suggestions remain separate from captured facts.

The primary report is a reading-first construction guide, with measured design overview, ordered natural-language summaries and individual feature property tables. Sketch drawings are deterministic SVGs of supported captured line/circle geometry, with short point labels cross-referenced to native IDs and local/world coordinates. Unsupported curves are explicitly omitted from drawings, not approximated. Full native records remain available in the standalone context's technical appendix. No source-specific recognition code or AI inference.

## Optional timeline views

An opt-in owner selection generates native images of successive timeline prefixes using disposable in-memory rollback and temporary saved checkpoints. This does not reconstruct the original edit chronology. Never mutate the input or advance past its saved history marker; distinguish suppressed and rolled-back entries. Keep native request/response evidence, manifest and PNGs; discard intermediate .sc files. Empty states may not have a drawable solid, and sketch views remain separate. Use existing build-data publication.

## Responsibility cleanup (#25)

Repository CI execution belongs in `modules/ci/`: `native.py` owns native acceptance, `installed.py` runs the isolated wheel gate, `presentation.py` qualifies rendered Pages, and `runtime.py` validates the root `runtime.yml` selection. These modules are not included in the public wheel. Workflow YAML declares runner setup, actions, entrypoints and artifact transfer only. Adapter-supported engine versions remain a compatibility contract; the runtime configuration selects the engine/image and must match it.

The public package separates these responsibilities: adapters acquire native evidence, analysis derives facts and candidates, project orchestration selects and processes saved designs, and presentation owns Markdown reports, Hugo source, page links and downloadable evidence. Keep the existing public CLI and consumer imports during the split; do not create an extra facade hierarchy. Disposable native probe/fixture creation is repository-only in `modules/ci/probe.py`; use the documented checkout command instead of the former `python -m cad_analyzer.probe` development entrypoint. Preserve tests, output schemas and routes. Use the shared Python style, not ad hoc ordering. Forge reproduction (#24) follows these boundaries after cleanup.

The offline coding-style test checks public-before-private definition ordering for maintained source, modules, examples and tests. A definition-time exception requires an explicit `# stepdown: definition-time` comment on its definition. This is a focused architecture check, not a claim that every rule in the Google guide is enforced by a linter. Keep internal executable support scripts import-safe and use an explicit entry point.

## Optional Forge reproduction (#24)

`reproduction/converter.py` translates the supported, complete single-body history to deterministic public SCPF source, using measured profile geometry and existing bounded placement expression evaluation. `reproduction/runner.py` orchestrates optional installed Forge compile/replay, immutable-source checks and candidate capture. `reproduction/comparison.py` supplies the experiment's native measurement/history acceptance criteria through the verification library's numeric comparison API. No model-specific improvement recipe, automatic AI or surface-equivalence claim. `pages/reproduction.py` only presents retained evidence. `project.py` selects owners explicitly and passes the existing snapshot; no duplicate source capture for reproduction. Ordinary report generation does not import SCPF or verification. CI owns exact dependency checkout and wheel installation via `dependencies.repos`. The sampled surface comparison delegates to the verification library's public compare_mesh_surfaces API, using the exact qualified dependency pin. The native adapter exports temporary STL files in fixed world coordinates at 0.02 mm chord; export manifests and hashes are retained, not duplicate meshes. Both sampled maxima must be at most 0.05 mm as well as native checks passing.

## Reviewable parameter sharing (#32)

Keep the deterministic baseline source and verified native candidate unchanged. Extend mapping.json additively with one scalar provenance row for each emitted field: source feature and parameter IDs, native label/unit/expression/value, factor, emitted default and quantity. Preserve measured sketch offset precision explicitly. Do not recover symbolic dependencies or rename baseline fields in this stage. A review proposal may share only the diameter of warning-free repeated cylinder cuts with matching component, body target, axis, shape dimensions, exact values and identical nonempty native expressions referencing known parameters. Equal numeric values alone are insufficient. Preserve placement, operation order and every unrelated field. Candidate generation is explicitly separate from the verified baseline; the first native gate selects one observed pair in the current Middle Coupler. Candidate default must pass existing measurements/history and sampled surface checks; a separately replayed edit must verify affected native radii, unchanged unrelated feature inputs/placements and expected volume response. No claim of original design intent or arbitrary-edit validity. No automatic pattern replacement. Publish only after qualification.

The review stage `reproduction/parameter_review.py` automatically uses the existing snapshot, recognition.json and baseline mapping.json when ordinary Forge reproduction is enabled. No consumer feature selection or edit value. The initial execution budget is one candidate family per checkpoint, ranked by most independent fields removed, smallest diameter and stable feature order. A +0.1 mm diameter increase is a qualification probe, not a design requirement. All proposals remain visible; only the selected candidate is replayed. Unsupported families are not guessed. Evidence lives below reproduction/parametric/, with explicit no_candidate, blocked, unsupported, different or pass status, and is included in the existing archive and reproduction page. Failed reviews never replace or downgrade the independent baseline. Consumer adoption needs only an analyzer pin and evidence checks.

## Combined independent diameter families (#36)

Select at most four mutually disjoint supported cut-diameter families from the existing deterministic ranking. Overlapping feature IDs or generated fields cannot be combined. Generate one combined default candidate, preserving all feature operations and exact dimensions, and verify it once against the original. Replay each selected parameter's +0.1 mm edit independently from that same default candidate, checking all other inputs and placements. The overall candidate passes only if default geometry and every selected edit pass. Keep any failures explicit, retain baseline unchanged, report unselected proposals as not tested. No extra owner configuration. Existing review schema is extended with selected_families and edit_trials; proposal/edit remain first-family evidence for existing readers. First trial stays under edit/, additional trials under edits/<parameter>/. Every trial has its own status, evidence, and downloads. No automatic depth or pattern sharing in this slice.

## Progressive profile compaction (#38)

Recognize consecutive clean single-region offset sketches and positive extrusions with the same principal frame, target, operation, distance and ordered line/arc topology. Fit each measured offset and profile coordinate as base + index * step, validate every section at 1e-10 mm absolute tolerance, match the exact converter-generated source blocks and reject reused fields/handles. Preserve native sketch names, operation order, count and full history; generate ordinary Python/Forge loops, not Loft or a different CAD feature. The automatic review combines supported diameter sharing and progressive profile compaction in one default candidate; the controlled diameter trials use the same compact source. Profile-only candidates are permitted, but report that only default geometry is verified and no profile edit is qualified. Evidence records measured laws, removed fields, line counts and residual. No owner configuration or inferred original design parameters. Independently qualify actual default geometry and the existing controlled edits before publishing. Failed review leaves the independent baseline untouched.

## Mirrored profile reuse (#40)

Reuse the existing section discovery and validated line/arc regions. For consecutive sections at the same measured plane offset, with identical frame, target, operation, distance and extent, compare the complete closed seed boundary against each member under the four origin-axis sign transforms. Permit cyclic starting-edge changes and reversed traversal, accounting for the reflected or reversed arc direction; match endpoints, centers or through points at the existing 1e-10 mm tolerance. Require unique, distinct transforms and at least three sections. Ambiguous symmetries, different arcs, unrelated history or reused sketch handles remain independent. Emit one seed profile in an ordinary Python loop with sign multipliers, preserve each original offset and distance declaration and sketch name, and retain the same sketch/extrude operations and order. The individual curve traversal order may differ; qualify native history, default geometry and sampled surfaces, and existing independent diameter edits before publication. Do not claim recovered constraints or qualified symmetry/profile edits. No new owner settings, no extra native default replay for this optimization. Record separate mirrored_profiles evidence in the existing review.

## Cross-model improvement qualification (#42)

The installed-package gate runs the same native analysis, baseline reproduction and automatic improvement stage on independent directly constructed native fixtures: a drilled plate (shared expression-backed diameter plus literal-only unrelated holes), mirrored reliefs (three XY sections, arbitrary names and cut operation), and a progressive boss (five positive joins). Native commands and expectations live under tests/fixtures/improvements, never in the package. Existing real Wall Hook and Coupler cases remain regression tests. One container, existing probe, one source capture per fixture; no alternative model-specific execution path. A passing fixture requires independent default geometry verification, original source identity, exact recognized family counts and qualified selected edits. Profile edits remain explicitly unqualified.
