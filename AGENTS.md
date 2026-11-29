# Agent guidance

Start by inspecting branches, issues and pull requests, then read this file and the canonical main version of docs/plan.md. Read docs/architecture.md before changing code.

This repository owns read-only CAD inspection, normalized analysis, revision comparison, modeling hints and reporting. Actual research trajectories belong in a separate consumer repository. Do not duplicate Forge, CAD verification, command reference, CI or runtime ownership.

Write maintained engineering text in English; interact with the user in their language. Follow the shared engineering principles in https://github.com/brainboxemb/meta.cad.solidcraft/blob/main/docs/engineering-principles.md.

Document each substantive change under docs/changes/ and obtain explicit approval before implementing. Keep the plan canonical on main. Keep raw engine evidence separate from derived facts and hypotheses. Never silently alter the inspected design. Do not claim engine behavior from command documentation alone.

Prefer focused modules and offline unit tests with separate fixtures and expected results. Use native engine tests for engine-specific behavior; batch compatible queries and avoid repeated runtime startup.
