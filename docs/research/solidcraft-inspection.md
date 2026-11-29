# SolidCraft inspection research

Tracking: #1. Target SolidCraft 0.50.0, runtime v0.3.8. The versioned command catalog in tool.cad.reference supplies discovery evidence, not execution evidence.

| Command | Intended evidence |
| --- | --- |
| document.inspect | Document, body measurements, sketch counts, feature timeline summary |
| timeline.inspect | Feature definition, named inputs, errors and warnings |
| sketch.inspect | Sketch detail |
| parameters.list | Expressions, evaluated values, dependencies, cycles |
| component.list | Component and occurrence structure |
| model.faces / model.edges | Optional detailed geometry |
| timeline.dependents | Dependency information; qualify cost and non-mutation first |
| timeline.export_script | Reconstructed script, not original interaction history; catalog excludes components/assemblies and identifies omitted content |
| document.revision | Candidate lightweight live change detector; counter is process-scoped and documented identity semantics need qualification across reopen |
| document.list | Active document and dirty state; not a change-event API |
| engine.describe | Version-specific typed contracts where available |

## First native probe

Create an independent plate, add a sketch-based through cut, change the thickness parameter, rename the cut, then suppress it. Save each checkpoint, reopen it for inspection, and retain ordered requests, raw responses, input hash and elapsed time. Compare source hashes before/after capture. The probe exercises saved-state inspection, not GUI edit events.

The next research steps are identity comparison, normalized coverage, repeated cuts versus native patterns, assemblies, reorder, undo/redo and live observation. Unknown capabilities remain untested. Do not infer the original interaction chronology from feature order or reconstructed scripts.

Prefer one batched inspection per checkpoint when possible, and keep pure analysis offline. No mutation commands may be accepted by the capture CLI. Mutation is confined to disposable probe fixtures.
