# 0001 — Qualify SolidCraft design inspection

Status: proposed, awaiting explicit approval. Tracking: #1.

## Purpose

Determine what native SolidCraft 0.50.0 exposes before freezing the snapshot schema. The command catalog at https://github.com/brainboxemb/tool.cad.reference/tree/main/reference/solidcraft/versions/0.50.0 provides discovery evidence, not execution evidence.

## Candidate commands

| Command | Intended evidence |
| --- | --- |
| document.inspect | Document, body measurements, sketch counts, feature timeline summary |
| timeline.inspect | Feature definition, named inputs, errors and warnings |
| sketch.inspect | Sketch detail; qualify actual response coverage |
| parameters.list | Expressions, evaluated values, dependencies, cycles |
| component.list | Component and occurrence structure |
| model.faces / model.edges | Optional detailed geometry |
| timeline.dependents | Dependency information; qualify cost and non-mutation first |
| timeline.export_script | Rebuild script, not original interaction history; catalog excludes components/assemblies and identifies omitted content |
| document.list | Active document and dirty state; not a change-event API |
| engine.describe | Version-specific typed contracts where available |

## Native qualification

Use the existing pinned runtime and exact version provenance. Build small independent fixtures: plate, repeated cuts, native pattern and a small assembly. Capture checkpoints around creation, parameter edits, rename, suppression, reorder, undo/redo and reopen where supported. Establish stable identity scope and what cannot be reconstructed. Inspect saved documents read-only and use disposable fixtures for mutation experiments. Verify no design change during capture. Investigate supported live observation; if events are unavailable, start with explicit checkpoints and consider bounded polling later.

Record raw responses, omissions, errors, command counts and runtime starts. Compare repeated identical captures for deterministic normalized output. Keep capture commands batched when the runtime permits it. Do not invent missing fields or infer original UI operations from reconstructed scripts.

## Acceptance

Publish a capability matrix with observed evidence, limitations and proposed snapshot fields; include at least one reproducible native run and fixtures with separate expected results. Distinguish documented, observed, unsupported and untested capabilities. Use findings to propose the next implementation change. No Forge API changes, live writer, or automatic conversion in this change.
