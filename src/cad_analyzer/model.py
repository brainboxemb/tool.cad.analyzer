"""Provisional evidence-backed snapshot contract; no engine execution."""
from __future__ import annotations

import json
from pathlib import Path


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def indexed(rows, key):
    """Reject ambiguous identity instead of silently overwriting rows."""
    if not isinstance(rows, list):
        raise ValueError(f"Expected list indexed by {key}")
    result = {}
    for row in rows:
        identity = row[key]
        if isinstance(identity, bool) or not isinstance(identity, (str, int)):
            raise ValueError(f"Invalid {key}: {identity!r}")
        if identity in result:
            raise ValueError(f"Duplicate {key}: {identity!r}")
        result[identity] = row
    return result


def feature_component(detail, components):
    """Resolve a feature's component from explicit or unique inventory evidence.

    SolidCraft omits the component field for some root-level histories. Do
    not guess a root ID: component.list must identify the owning feature or
    sketch unambiguously when the definition omits the field.
    """
    definition = detail["definition"]
    if "component" in definition:
        identity = definition["component"]
        if type(identity) is not int:
            raise ValueError("Invalid explicit feature component")
        return identity
    collection = "sketches" if detail["type_name"] == "Sketch" else "features"
    owners = [row["id"] for row in components
              if detail["name"] in row.get(collection, [])]
    if len(owners) != 1 or type(owners[0]) is not int:
        raise ValueError("Missing or ambiguous feature component")
    return owners[0]
