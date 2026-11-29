# CAD analyzer

Reusable, read-only CAD design inspection, incremental analysis and modeling hints. SolidCraft is the first engine. Actual design research trajectories belong in a separate consumer repository.

## Development

Python 3.10+; no third-party dependencies for the initial inspection probe.

```sh
python -m pip install -e .
python -m unittest discover -s tests/unit -v
cad-analyzer capture path/to/model.sc --out build/capture
python -m cad_analyzer.probe --out build/probe
cad-analyzer report build/capture --out build/report
cad-analyzer trajectory build/probe --out build/trajectory
```

Native commands require SolidCraft CLI 0.50.0 (or use the existing v0.3.8 runtime image). The capture command is read-only and refuses existing output directories. For detail, pass repeated `--feature NAME` and `--sketch NAME` options. Raw engine results and their ordered request list are retained.

The probe creates disposable designs, saves explicit checkpoints and captures their native responses. Offline reporting produces a provisional normalized snapshot, Markdown, evidence-backed hints and checkpoint differences. The trajectory command requires explicit parent lineage; it does not match arbitrary unrelated models. Live monitoring is not implemented.

See [plan](docs/plan.md), [architecture](docs/architecture.md), [inspection research](docs/research/solidcraft-inspection.md) and [handoff](docs/handoff.md).
