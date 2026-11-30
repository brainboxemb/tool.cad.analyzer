# Agent guidance

Start by inspecting branches, issues and pull requests, then read this file and the canonical main version of docs/plan.md. Read docs/architecture.md before changing code.

This repository owns read-only CAD inspection, normalized analysis, revision comparison, modeling hints, reporting and optional deterministic Forge reproduction of supported saved histories. Never alter the original native model. Forge execution and numeric verification use their existing public owners; no AI or model-specific recipe in the analyzer. Actual research trajectories belong in a separate consumer repository. Do not duplicate Forge, CAD verification, command reference, CI or runtime ownership.

Write maintained engineering text in English; interact with the user in their language. Follow the shared engineering principles in https://github.com/brainboxemb/meta.cad.solidcraft/blob/main/docs/engineering-principles.md.

Use issues, focused pull requests and the canonical plan. During initial research no separate numbered change documents or approval gates are required for ordinary iterations. Record significant architecture decisions and discuss breaking public contracts before implementation. Keep raw engine evidence separate from derived facts and hypotheses. Never silently alter the inspected design. Do not claim engine behavior from command documentation alone.

Prefer focused modules and offline unit tests with separate fixtures and expected results. Use native engine tests for engine-specific behavior; batch compatible queries and avoid repeated runtime startup.

Keep the independently installable, versioned Python package at the repository root (pyproject.toml and src/cad_analyzer/). Keep internal tooling separate under modules/ where needed; no cadlib/ relocation without a concrete ownership need. Keep the smoke consumer dependency-only. External analysis projects use template.cad.analysis-project with a simple manual enabled flag, not SCons or a cache engine. Prioritize analysis correctness and useful evidence-backed modeling hints over infrastructure. Do not duplicate shared CI in this repository.

Use the shared [Hugo Pages styling](https://github.com/brainboxemb/meta.cad.solidcraft/blob/main/docs/hugo-pages-styling.md). The analyzer owns the packaged site shell; preserve analyzer-specific reports and avoid consumer CSS copies.

Follow the shared [Python coding style](https://github.com/brainboxemb/meta.cad.solidcraft/blob/main/docs/python-coding-style.md), including public/high-level-first stepdown ordering, for library, support modules and tests. Keep workflows declarative; repository-only executable CI logic belongs in modules/ci/. Select native runtime in root runtime.yml, not workflow scripts. Separate domain analysis, project orchestration and presentation by actual ownership; do not introduce pass-through layers.

Automatic improvements must be reusable beyond the first real design. Model names, feature IDs, expected dimensions and counts belong in fixtures, never optimizer rules. Qualify positive cases on independently constructed native designs with differing geometry, feature counts and operations; retain real-model regression and rejection tests. No recipe solely for one model or optimization solely to reduce line count. Prioritize demonstrated design relationships and preserve explicit unsupported/no_candidate outcomes. Do not silently relax recognition guards to make a particular fixture pass.
