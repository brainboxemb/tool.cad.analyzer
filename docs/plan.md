# tool.cad.analyzer plan

Canonical unfinished-work plan on main. This repository owns reusable CAD design analysis, revision comparison, reporting and modeling hints; actual design research trajectories are separate consumers.

## Current accepted baseline

Repository initialized; no executable analyzer or qualified native behavior yet. SolidCraft 0.50.0 is the proposed first qualification target.

## Lane rule

Bootstrap documentation on main. Proposed implementation lanes: short-lived branches into dev by squash, then qualified dev into main by merge commit. Establish dev with the first approved implementation; do not release before native qualification.

## Active workstreams

### WS1 — Native inspection qualification

Proposed change 0001 / #1. Confirm available evidence, identity stability, capture cost and live observation support. Await explicit approval before implementation.

### WS2 — Analyzer implementation

After WS1, propose snapshot model, adapter, deterministic JSON/Markdown report and revision diff. Add independent rules and modeling hints after the evidence contract is proven. External Forge/MCP integration and Pages examples follow qualified outputs.

## Open issue assignment

| Issue | Lane/owner | Status | Next action |
| --- | --- | --- | --- |
| #1 | analyzer | now | Approve change 0001, then execute native qualification |

## Next checkpoint

A reproducible, version-pinned native inspection capability matrix. No release or claim of live support before the evidence is available.
