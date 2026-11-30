# tool.cad.analyzer plan

Canonical unfinished-work plan on main. The analyzer owns reusable read-only CAD inspection, reporting and hints; design research projects remain external consumers.

## Baseline

Initial research, SolidCraft 0.50.0 / runtime v0.3.8. PRs #2–#8 qualified saved checkpoints, reports/diffs, circular cut pattern hints, automatic details, nested assembly placement and a native Hugo smoke site. The template consumer has built an exact candidate wheel and published durable output. No stable analyzer release yet.

## Priorities

- #25 (first): simplify CI, externalize native runtime configuration, audit Python style and separate analysis, project orchestration and presentation responsibilities. Preserve installed package and consumer contracts. Complete this before #24.
- #24: optional end-to-end Forge reproduction using the qualified converter, installed dependencies, replay and verification, and the existing model analysis pages. Normal analysis remains independent of Forge.

- #22: align analyzer Pages with the shared Hugo/Hextra visual baseline; qualify rendered desktop/mobile light/dark views and propagate the packaged site through the existing template pin.

- #18: make the analysis and context downloads prominent, package portable analysis evidence, present native construction thumbnails before technical detail and shorten the right-hand section index. Qualify through the external template and model-development consumer.

- #16: qualify opt-in native timeline step previews on Wall Hook, retaining source identity and explicit marker/suppression coverage. Publish PNGs and a manifest, not temporary native checkpoints. Extend to assemblies only after native qualification.

- #9: retain the standard root Python package layout and qualify an installed wheel with the simple template consumer. No cadlib/ relocation; keep internal tools outside the distribution. No SCons, CAD-CI cache integration or elaborate build infrastructure. The user explicitly chose manual enable/disable and simple builds.
- #7: verify Pages activation and retain the useful smoke examples. Consumer project infrastructure belongs to template.cad.analysis-project.
- #1: prioritize meaningful analysis of real saved designs, feature dependencies and export limitations, parameter/sketch/assembly semantics, evidence-based hints and useful Forge translation guidance. PR #12 delivered a self-contained context page and Markdown for Instant-mode AI use. Make the primary page a visual step-by-step construction guide (with exact sketch views and world/local coordinate tables; raw details in a separate context appendix), then qualify reconstruction against the actual native model, followed by only useful generic relationships. Do not embed AI or model-specific recognition code. Improve interpretation, not merely the number of captured fields. Use actual native tests and distinguish facts from hypotheses.

## Deferred

Live monitoring and persistent session/undo-redo research are phase 2. Advanced build caching is not a requirement.

Main plus short-lived issue branches. No separate numbered change process for ordinary early development.
