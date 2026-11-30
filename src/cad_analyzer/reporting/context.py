"""Self-contained reconstruction context: native facts, not guessed Forge code."""
from __future__ import annotations

import json

from ..analysis.assembly import inventory
from ..analysis.patterns import observations
from .recognition import summary_lines
from .construction import construction_outline


def render_context(snapshot, recommendations, recognition=None):
    """A portable Markdown dossier requiring no other files to read the facts."""
    lines = [
        "# Design reconstruction context", "",
        "This document describes a saved CAD state, not the original script or edit chronology.",
        "Start with the design overview and step-by-step construction guide. The technical appendix retains exact native records for reconstruction.",
        "Consult the target CAD API separately. Preserve editable history; verify the rebuilt geometry.",
        "Do not invent missing dimensions, constraints, body identities or design intent.", "",
    ]
    lines.extend(construction_outline(snapshot))
    if recognition is not None:
        lines.extend(summary_lines(recognition))
    lines.extend(["## Technical appendix", "", "The following records preserve exact captured definitions and selectors. Read the guide above first.", "", "### Source and coverage"])
    coverage = snapshot["coverage"]
    _json(lines, "Source identity and document units:", {
        "source": snapshot["source"], "units": snapshot["document"]["units"],
        "marker": snapshot["document"]["marker"], "scope": coverage["scope"],
        "captured_feature_ids": coverage["feature_details"],
        "captured_sketch_ids": coverage["sketch_details"],
    })
    lines.extend(["## Parameters", "",
                  "Native expressions and evaluated values are distinct. Equal numbers do not establish a shared parameter.",
                  "The native uses/used_by fields are the reported expression dependencies."])
    _json(lines, "Parameter records:", snapshot["parameters"])
    _json(lines, "Reported parameter cycles:", snapshot["parameter_cycles"])
    lines.extend(["## Ordered native feature history", "",
                  "Component, sketch, target and selector references retain their native meaning.",
                  "An absent detail or an omitted field is unknown. Suppressed/rolled-back entries must not be blindly executed.",
                  "A body name or geometric selector is not a proven persistent topology identity.", ""])
    for order, item in enumerate(snapshot["features"], 1):
        row, detail = item["summary"], item["detail"]
        lines.append(f"### Step {order} — feature {row['id']}")
        _json(lines, "Native summary:", row)
        if detail is None:
            lines.extend(["Detail not captured; reconstruction requires further inspection.", ""])
        else:
            _json(lines, "Native feature detail (definition, inputs, state, omissions):", detail)
    lines.extend(["## Sketch reconstruction", "",
                  "Curve/point coordinates in the sketch plane are local 2D coordinates, not world XYZ.",
                  "Use origin + u*x_dir + v*y_dir with the corresponding plane frame.",
                  "Captured world points and world_plane are separate from component-local placement.",
                  "Keep curve IDs, endpoints, constraints, profiles and linked geometry together.", ""])
    for item in snapshot["sketches"]:
        row, detail = item["summary"], item["detail"]
        lines.append(f"### Sketch {row['id']}")
        _json(lines, "Native sketch summary:", row)
        if detail is None:
            lines.extend(["Sketch geometry not captured.", ""])
            continue
        # All captured keys are retained, including newly encountered curve types.
        collections = ("points", "curves", "constraints", "profiles", "profiles_3d",
                       "links", "wires", "wire_constraints")
        _json(lines, "Frames, solver state and other native metadata:",
              {k: v for k, v in detail.items() if k not in collections})
        for key in collections:
            if key in detail:
                _json(lines, key.replace("_", " ").capitalize() + ":", detail[key])
    lines.extend(["## Component ownership and placements", "",
                  "Native component definitions below contain local occurrence transforms in native column order.",
                  "Derived placement matrices below are row-major matrices acting on column vectors.",
                  "Do not multiply world transforms twice or interpret repeated occurrences as new definitions."])
    _json(lines, "Native component records:", snapshot["components"])
    _json(lines, "Derived component/occurrence inventory:", inventory(snapshot))
    lines.extend(["## Final geometry checks", "",
                  "These are measured final-state checks, not construction instructions or proof of equivalence."])
    _json(lines, "Body measurements:", snapshot["bodies"])
    lines.extend(["## Observed patterns and optional suggestions", "",
                  "Suggestions are hypotheses for review, not instructions to change the design.",
                  "Preserve the captured design unless a redesign is explicitly requested."])
    _json(lines, "Recognized native patterns:", observations(snapshot))
    _json(lines, "Modeling hints:", recommendations)
    if recognition is not None:
        _json(lines, "Derived repeated design structure evidence (review only):", recognition)
    lines.extend(["## Reconstruction limits", "",
                  "Only the captured fields are described. Feature-specific omissions, uncaptured operations, "
                  "appearances, drawings, configurations and unsupported relations may require additional inspection.",
                  "Do not assume complete coverage of the native document, exact feature dependencies, "
                  "or recovery of the original parametric source. Verify the resulting model independently.", ""])
    return "\n".join(lines)


def _json(lines, label, value):
    """JSON lines for arrays; preserve complete captured records and precision."""
    lines.extend(["", label, "", "~~~json"])
    if isinstance(value, list):
        lines.extend(["["] + [
            "  " + json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False)
            + ("," if i + 1 < len(value) else "")
            for i, row in enumerate(value)
        ] + ["]"])
    else:
        lines.append(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))
    lines.extend(["~~~", ""])
