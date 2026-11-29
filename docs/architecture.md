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

## Package layout (proposed)

- src/cad_analyzer/adapters/solidcraft: engine access and normalization boundary.
- src/cad_analyzer/model: versioned snapshot and report contracts.
- src/cad_analyzer/analysis: structural analysis and revision comparison.
- src/cad_analyzer/rules: independent evidence-based hints.
- src/cad_analyzer/reporting: deterministic JSON and Markdown.
- src/cad_analyzer/cli: thin entry point.
- tests/unit, tests/functional, tests/integration, tests/fixtures: separate test code and evidence/expectations; document each scenario.

Start small; introduce modules as needed rather than empty layers. No dedicated runtime image, database, GUI or additional MCP server in the initial scope.

## Saved-design projects (phase 1)

The project layer discovers owners under analysis/, captures .sc inputs, compares only explicitly numbered revision folders and renders native previews. It generates Markdown content and downloadable evidence for a shipped Hugo/Hextra shell. It is not a second CAD engine or a generic CAD CI scheduler. The smoke consumer stages independent native fixture outputs and invokes the same project CLI. The CI artifact and separate Pages deployment keep CAD execution independent of publication. Full rebuilds are intentional for initial qualification; incremental caching and external consumer integration follow. Live session observation is phase 2.

## Package and consumer boundary

The current cad-analyzer distribution (import cad_analyzer) is the analyzer product. Retain one canonical implementation in this repository; expose stage operations through a documented Python API and thin CLI. Build a wheel and exercise it from an isolated consumer working directory. During development the smoke consumer uses a wheel built from the exact candidate commit; external consumers will pin a released version or explicitly qualified source revision. Do not duplicate the analyzer code in a consumer, or require access to this repository's checkout at runtime.

Proposed consumer layout (qualify in examples/smoke-project before external adoption):

    cad-ci.yml
    .github/workflows/
    modules/
      analyzer/
        ci.yml
        builder.yml
        pyproject.toml
        src/
        tests/
      pages/
        ci.yml
        builder.yml
        pyproject.toml
        src/
        tests/
    analysis/
      <owner>/
        ci.yml
        analysis.yml (optional)
        model.sc OR revisions/NNN-name.sc

Exact builder locations and module discovery must follow the released CAD-CI schema; use builder aliases, not a new local executor. Avoid empty wrapper packages where no consumer-specific Python is needed. Analysis owners do not own executable orchestration. Root cad-ci.yml owns dependency pins, discovery and shared CI policy, item ci.yml owns build identity/selection, analysis.yml owns domain settings (analysis, previews and publication metadata). No build.yml unless a demonstrated need remains after using shared targeted selection.

### Stage and freshness contract (proposed)

- Native capture: source bytes, exact engine/runtime and capture implementation.
- Native preview: source bytes, exact engine/runtime, renderer implementation and preview options.
- Offline normalization, analysis, rules, report: raw evidence and relevant analyzer implementation/configuration.
- Revision difference: current and preceding normalized snapshots within the same declared lineage.
- Pages: complete accepted durable output and presentation implementation/configuration; no native execution.

Use lib.py.cad.ci and tool.cad.ci for build planning, SCons dependency/freshness/cache, durable scope updates and publication. Qualify how per-checkpoint/stage dependencies can be expressed with the released interface; if generic mechanics are missing, raise the issue with their owner. Do not implement an analyzer-specific cache, Git diff scheduler or durable publisher. No-op runs must do no native analysis or preview work. Add/edit/delete tests must establish the correct affected set and removal of stale results. A failed candidate must not replace the accepted durable scope.

The current monolithic project CLI and artifact site are a qualified prototype, not proof of incremental build support. Replace or adapt the prototype only after the new staged smoke path passes. Live monitoring remains phase 2.
