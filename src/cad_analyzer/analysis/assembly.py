"""Assembly definition graph and derived occurrence paths.

Native full component.list transforms use four columns; normalized matrices
use rows and column vectors. A placement is not a component definition, and
a shared nested placement can appear under multiple world paths.
"""
import math

from ..model import indexed


IDENTITY = [[float(i == j) for j in range(4)] for i in range(4)]
MAX_PATHS = 100_000


def inventory(snapshot):
    nodes = indexed(snapshot["components"], "id")
    if 0 not in nodes or nodes[0]["parent"] is not None:
        raise ValueError("Missing assembly root")
    definitions = [{k: c[k] for k in ("id", "name", "parent", "bodies", "features", "sketches", "construction")}
                   for c in nodes.values()]
    placements = {}
    children = {}
    for parent, node in nodes.items():
        children[parent] = []
        for raw in node["children"]:
            pid = raw["id"]
            if pid in placements or raw["parent"] != parent or raw["component"] not in nodes or raw["component"] == 0:
                raise ValueError("Invalid or duplicate occurrence edge")
            p = {k: raw[k] for k in ("id", "name", "parent", "component", "grounded")}
            p["local_matrix"] = native_matrix(raw["transform"])
            placements[pid] = p
            children[parent].append(pid)
    # Check the other view of the same edges against the parent-child inventory.
    for cid, node in nodes.items():
        refs = indexed(node["occurrences"], "id")
        expected = {p["id"] for p in placements.values() if p["component"] == cid}
        if set(refs) != expected:
            raise ValueError("Inconsistent component occurrence inventory")
        for pid, raw in refs.items():
            p = placements[pid]
            if any(raw[k] != p[k] for k in ("id", "name", "parent", "component", "grounded")) or native_matrix(raw["transform"]) != p["local_matrix"]:
                raise ValueError("Inconsistent occurrence definition")
    # Validate all graph branches, including definitions with no root placement.
    done, active = set(), set()
    def validate(cid):
        if cid in active:
            raise ValueError("Cyclic component placement graph")
        if cid in done:
            return
        active.add(cid)
        for pid in children[cid]:
            validate(placements[pid]["component"])
        active.remove(cid)
        done.add(cid)
    for cid in nodes:
        validate(cid)

    paths = []
    stack = [(0, [], IDENTITY)]
    while stack:
        parent, path, world = stack.pop()
        if path:
            p = placements[path[-1]]
            paths.append({"path": path, "component": parent, "occurrence": p["id"],
                          "name": p["name"], "world_matrix": world})
            if len(paths) > MAX_PATHS:
                raise ValueError("Expanded assembly path limit exceeded")
        for pid in reversed(children[parent]):
            p = placements[pid]
            stack.append((p["component"], path + [pid], multiply(world, p["local_matrix"])))
    return {"schema": "assembly/0.1", "definitions": definitions, "placements": list(placements.values()),
            "world_paths": paths, "matrix_convention": "row-major, column vectors, translation in last column",
            "evidence": [snapshot["coverage"]["components_evidence"]]}


def native_matrix(columns):
    if (not isinstance(columns, list) or len(columns) != 4 or
            any(not isinstance(c, list) or len(c) != 4 for c in columns) or
            any(type(v) not in (int, float) or not math.isfinite(v) for c in columns for v in c)):
        raise ValueError("Invalid native placement matrix")
    rows = [list(row) for row in zip(*columns)]
    if any(abs(a - b) > 1e-8 for a, b in zip(rows[3], [0, 0, 0, 1])):
        raise ValueError("Expected affine native placement matrix")
    return rows


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
