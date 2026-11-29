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
