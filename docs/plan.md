# tool.cad.analyzer plan

Canonical unfinished-work plan on main. This repository owns reusable CAD design analysis, revision comparison, reporting and modeling hints; actual design research trajectories are separate consumers.

## Current baseline

Initial research phase; SolidCraft 0.50.0 / CAD runtime v0.3.8 is the first qualification target. The five plate checkpoints passed native capture in PR #2. PR #3 qualified the provisional offline snapshot/report and semantic checks for the five plate checkpoints; no public stable schema or release yet.

## Lane rule

Use main as stable and short-lived issue branches with PRs. Add a permanent dev lane only when parallel release/implementation work warrants it. Issues and PRs track ordinary development; separate numbered change records are not required during initial research.

## Active workstreams

### WS1 — Native inspection qualification

#1: capture real native responses for explicit checkpoints, compare identity across changes, establish coverage and cost. Initial capture CLI and probe are the first step; CI must qualify them. Test patterns, assemblies, reopen, undo/redo and live observation before claiming support.

### WS2 — Analyzer implementation

After WS1 evidence, define a normalized snapshot model, deterministic JSON/Markdown report and revision diff. Add independent evidence-based hints, followed by external Forge/MCP integration and Pages examples.

## Open issue assignment

| Issue | Lane/owner | Status | Next action |
| --- | --- | --- | --- |
| #1 | analyzer | now | Qualify shared nested assembly placement and incremental parameter edits, then live revision semantics; auto inventory qualified by #5 |

## Next checkpoint

A reproducible, version-pinned native inspection capability matrix. No release or claim of live support before evidence is available.
