# CAD analyzer

Reusable, read-only CAD design inspection, incremental analysis and modeling hints. SolidCraft is the first engine. Actual design research trajectories belong in a separate consumer repository.

## Development

Python 3.10+; no third-party dependencies for the initial inspection probe.

```sh
python -m pip install -e .
python -m unittest discover -s tests/unit -v
cad-analyzer capture path/to/model.sc --out build/capture
python modules/ci/probe.py --out build/probe
cad-analyzer report build/capture --out build/report
cad-analyzer trajectory build/probe --out build/trajectory
```

Native commands require SolidCraft CLI 0.50.0 (or use the existing v0.3.8 runtime image). The capture command is read-only and refuses existing output directories. Automatic detail collection is the default: discover the inventory then query all features and sketches by native ID in a second batch. Use `--summary-only` for one inventory batch or repeated `--feature NAME` / `--sketch NAME` to select a subset. Both native response arrays and their ordered requests are retained.

The repository-only probe in `modules/ci/probe.py` creates disposable designs, saves explicit checkpoints and captures their native responses. Offline reporting produces a provisional normalized snapshot, Markdown, evidence-backed hints and checkpoint differences. The trajectory command requires explicit parent lineage; it does not match arbitrary unrelated models. Live monitoring is not implemented.

See [plan](docs/plan.md), [architecture](docs/architecture.md), [inspection research](docs/research/solidcraft-inspection.md) and [handoff](docs/handoff.md).

## Saved-design projects and Pages

```sh
cad-analyzer build path/to/project --out build/site-source
hugo --source build/site-source --destination /absolute/path/to/site --baseURL https://example.github.io/project/
```

Inputs are `analysis/<owner>/model.sc` or `analysis/<owner>/revisions/NNN-name.sc`. Numbered filenames declare lineage; independent designs use separate owners. No metadata file is required. The build produces a Hugo/Hextra source tree including PNG previews, exact native files, reports, diffs and capture evidence. Hugo and Go are required only for website rendering (Hugo extended 0.169.0, Go 1.25 in CI). The output must be new; current builds are full builds. Only publish data intended to be public.

The [smoke project](examples/smoke-project/) exercises this same CLI with native fixture files. CI renders and verifies the site and uploads the `pages-site` artifact. The separate Pages workflow deploys a successful main artifact without rerunning CAD; select GitHub Actions as the Pages source in repository settings, then run Pages manually if needed.

Each report also includes `design-context.md`: a self-contained reconstruction dossier for a human or AI assistant. It retains ordered native definitions and selectors, sketch geometry/frames/constraints, parameter expressions and evaluated values, assembly placements, measurements and explicit limitations. The project site exposes it as a readable context page and downloadable Markdown. The context itself does not generate Forge code or prove geometry equivalence.

Reports also include `recognition.json` and a repeated-design-structures section in both the construction report and standalone reconstruction context. These derived candidates use the captured snapshot only (no extra native calls). They identify translation-equivalent line/arc sketch extrusions, same-shape primitive families, simple axis-aligned runs, shared-value candidates and explicit parameter-name references. The evidence includes feature IDs, response indexes and limitations. A recognized pattern or shared value does not establish design intent; verify any authored CAD replacement independently. Existing native pattern evidence and through-cut hints remain separate.

## Repository qualification

The root `runtime.yml` selects the exact native image and engine version. CI-only dependencies live in `modules/ci/requirements.txt`; run the native and presentation acceptance stages with `python modules/ci/native.py` and `python modules/ci/presentation.py` on a clean Linux build runner. Neither CI tooling nor its dependencies belongs in the installed analyzer wheel.

## Optional Forge reproduction

With the compatible Forge and CAD verification wheels installed (repository acceptance pins in `dependencies.repos`), select an analysis owner explicitly:

```sh
cad-analyzer build path/to/project --out build/site-source --forge-reproduction wall-hook
```

This generates `reproduction/model.py`, compiles and replays it to a separate native file, captures the candidate and compares native measurements and ordered history. The existing model page links a dedicated reproduction page with status, source, images and checks. `unsupported`, `blocked` and `different` are explicit results, not successes. Normal analysis still has no third-party dependency. A passing reproduction requires native measurement/history and independent bidirectional sampled surface screening. No automatic AI or semantic parameter optimization.

### Review-only parameter sharing

`mapping.json` records baseline scalar field provenance, including native parameter ID, expression, unit, value and emitted quantity/conversion factor. The Python reproduction API optionally accepts an explicit `shared_diameter_features` selection for a separately verified candidate. The selected family must match native cylinder-cut semantics and exact expression evidence; the independent baseline remains unchanged. Default-geometry acceptance does not qualify parameter edits. The native acceptance suite exercises a controlled diameter change on one current Middle Coupler pair and retains the candidate and edit evidence separately. Automatic candidate publication or original design-intent recovery is not part of this stage.

For explicit checkpoint selection through the Python project API, pass `forge_parameter_reviews={('middle-coupler', '001-baseline'): {'feature_ids': [15, 18], 'diameter_mm': 3.5}}` together with `forge_reproduction=['middle-coupler']`. The actual feature IDs are revision-specific. This produces a separate `reproduction/parametric/review.json`, default and edited source/native files, and a review section on the existing reproduction page. The default candidate must pass geometric verification; the controlled increase must pass edit checks separately. The baseline is retained unchanged. Template YAML configuration is not yet included.
