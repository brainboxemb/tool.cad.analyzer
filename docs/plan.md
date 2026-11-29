# tool.cad.analyzer plan

Canonical unfinished-work plan on main. The analyzer owns reusable read-only CAD inspection, reporting and hints; actual design research projects remain external consumers.

## Baseline and lanes

Initial research, SolidCraft 0.50.0 / runtime v0.3.8. PRs #2–#6 qualified saved checkpoint inspection, provisional reports and diffs, circular cut pattern hints, automatic details and shared nested assembly placement. Main plus short-lived issue branches; no separate numbered change process. No stable public release yet.

## Phase 1 — Saved-design project workflow (priority)

#7: generic project CLI, smoke consumer, native previews and Hugo/Hextra presentation. Verify the same CLI against twelve native saved states and publish only successful main output. Enable Pages in repository settings if necessary. The full-build smoke site passed CI in #8; actual Pages deployment still requires qualification.

#9 is the next implementation priority: installable analyzer wheel, modular smoke consumer integration using the released shared CAD-CI stack, declarative owner settings, per-checkpoint/stage freshness, durable build scopes and offline Pages. Verify dependency-only usage from an isolated working directory; prove incremental behavior with no-op/add/edit/delete and dependency/config changes before qualifying an independent consumer. Keep any generic CI gap in its owning repository.

#1: continue targeted inspection coverage as needed for real inputs (dependencies, export limitations, configurations, joints). Do not promise complete operation support.

## Phase 2 — Live monitoring (deferred)

Investigate revision/identity semantics in persistent sessions and undo/redo; reuse the offline analyzer. Do not implement live monitoring before the repository-based workflow is established.

## Open issues

| Issue | Status | Next action |
| --- | --- | --- |
| #7 | publication | Verify smoke site deployment |
| #9 | now | Qualify modular installed-dependency consumer and incremental CAD-CI integration |
| #1 | ongoing | Continue saved-design coverage as required; defer live session work |

## Next checkpoint

A browsable smoke-test Pages site and a qualified modular, dependency-only consumer with incremental build management. No external consumer repository created by the analyzer.
