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

## Observations from native run 46250355091

Raw capture artifact: https://github.com/brainboxemb/tool.cad.analyzer/actions/runs/46250355091/artifacts/15305801228. Responses are an ordered JSON array, one object per request. Feature and sketch IDs 1–4 survived reopen, parameter edit, rename and suppression in this trajectory. However, document.revision returned a different document_id and a different process-scoped revision at every reopen. Do not treat either as a persistent file identity. Match feature IDs only within explicitly supplied checkpoint lineage. Body and parameter names are not stable identities. The through-all cut retains its sketch reference and definition when suppressed; its recorded distance is 0, not a physical cut depth. The face-attached sketch origin follows the changed thickness. Native parameter dependencies include the derived extrusion dimension d1. The five volume measurements were 4800, 4598.938070170252, 6898.407105255379, 6898.407105255379 and 7200 mm³. Full geometry equivalence is not proven by these measurements.

## Pattern qualification

Three independent test designs compare individually authored circular cuts, a native rectangular feature pattern, and a native rectangular sketch pattern. The initial hint requires captured detail for consecutive simple through cuts with equal circle radii, explicit identical targets, the same world plane and at least three equally spaced non-overlapping circles. It does not rewrite features or assert equivalence; 2-D grids, linked circles, arbitrary profiles and cross-component geometry are deferred. See tests/fixtures/patterns/README.md.

Native run 46251659839 produced the same volume (4196.814210510758 mm³), bounding box (60 x 20 x 4 mm) and face count (9) in all three strategies. Timeline counts: 8 separate-cut, 5 feature-pattern and 4 sketch-pattern entries. Only the separate-cut design received the repeated-cut hint. The native feature pattern appears as RectangularPatternFeature; sketch patterns are evidenced by pattern_point and pattern_radius constraints, not a separate timeline feature. Record these observations distinctly from the suggested rewrite. No performance advantage or exact equivalence is inferred from feature counts.

## Automatic saved-design inventory

The default capture discovers all timeline and sketch IDs using one inventory batch, then requests their details in one further batch. The two native sessions are intentionally separate; identity is only matched within the same saved source bytes, checked by SHA-256 before, between and after batches. Each raw array is retained as emitted. `capture/2` lists batches and snapshot coverage maps global evidence indexes to file/local indexes. Older capture/1 remains readable. Targeted and summary-only capture remain available. No live session or multi-document matching is implied.

## Assembly qualification

Full component.list provides definitions plus their occurrence placements and child edges. The analyzer retains native evidence and derives world transforms by composing local transforms along complete occurrence-ID paths. Native matrices are interpreted as four columns (normalized output uses rows with column vectors); noncommuting rotation/translation is included in the qualification fixture. A repeated parent creates multiple world paths for the same nested occurrence ID, not cloned definitions. The fixture checks parametric changes to local placement and propagated world origins. No claims yet about joints, pending moves or configuration semantics.
