# Agent guidance

Start by inspecting branches, issues and pull requests, then read this file and the canonical main version of docs/plan.md. Read docs/architecture.md before changing code.

This repository owns read-only CAD inspection, normalized analysis, revision comparison, modeling hints and reporting. Actual research trajectories belong in a separate consumer repository. Do not duplicate Forge, CAD verification, command reference, CI or runtime ownership.

Write maintained engineering text in English; interact with the user in their language. Follow the shared engineering principles in https://github.com/brainboxemb/meta.cad.solidcraft/blob/main/docs/engineering-principles.md.

Use issues, focused pull requests and the canonical plan. During initial research no separate numbered change documents or approval gates are required for ordinary iterations. Record significant architecture decisions and discuss breaking public contracts before implementation. Keep raw engine evidence separate from derived facts and hypotheses. Never silently alter the inspected design. Do not claim engine behavior from command documentation alone.

Prefer focused modules and offline unit tests with separate fixtures and expected results. Use native engine tests for engine-specific behavior; batch compatible queries and avoid repeated runtime startup.

Develop the analyzer as an independently installable, versioned Python package. Keep consumer-specific Python integration in standalone modules/ items with their own configuration and tests; analysis owners hold native inputs and declarative metadata only. The smoke consumer must use the installed analyzer dependency rather than importing its source tree. Shared CAD-CI owns scheduling, SCons signatures/cache, durable build output and publication. Do not implement competing generic build logic.
