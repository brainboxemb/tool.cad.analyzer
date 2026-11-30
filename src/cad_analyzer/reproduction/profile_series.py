"""Compact measured progressive and mirrored sketch/extrude series.

Only trusted output from the deterministic converter is rewritten. Native
topology, operation, target, frame and measured scalar provenance constrain
the recognition; every intermediate coordinate must satisfy the fitted law.
"""

from math import isfinite
import re

from .profiles import emit, regions
from ..model import feature_component

FIT_TOLERANCE_MM = 1e-10
MIN_SECTIONS = 3


def compact_profiles(source: str, snapshot: dict, mapping: dict) -> tuple[str, list]:
    """Return a separate compact candidate and evidence of accepted series."""
    runs = _runs(snapshot, mapping, lambda section: section["signature"])

    evidence = []
    for run in runs:
        if len(run) < MIN_SECTIONS:
            continue
        fit = _fit([section["values"] for section in run])
        if fit is None:
            continue
        laws, residual = fit
        # A progressive stack must change both its section plane and its shape.
        if laws[0][1] == 0 or not any(step != 0 for _, step in laws[1:]):
            continue
        candidate = _rewrite(source, run, laws)
        if candidate is None:
            continue
        evidence.append({
            "sketch_ids": [section["sketch_id"] for section in run],
            "extrude_ids": [section["extrude_id"] for section in run],
            "count": len(run),
            "plane": run[0]["plane"],
            "operation": run[0]["operation"],
            "target": run[0]["target"],
            "offset_start_mm": laws[0][0],
            "offset_step_mm": laws[0][1],
            "distance_mm": run[0]["distance"],
            "coordinate_slots": len(laws) - 1,
            "coordinate_laws": [{"base_mm": base, "step_mm": step}
                                for base, step in laws[1:]],
            "maximum_fit_residual_mm": residual,
            "fit_tolerance_mm": FIT_TOLERANCE_MM,
            "removed_fields": [field["field"] for section in run
                               for field in section["fields"]],
            "source_lines_before": len(source.splitlines()),
            "source_lines_after": len(candidate.splitlines()),
            "status": "unverified_candidate",
            "scope": "Measured affine profile sequence, not recovered design intent",
        })
        source = candidate
    return source, evidence


def compact_mirrors(source: str, snapshot: dict, mapping: dict) -> tuple[str, list]:
    """Reuse a measured seed for distinct origin-axis reflections."""
    evidence = []
    runs = _runs(snapshot, mapping, lambda section: (
        section["signature"][:-1], section["values"][0]
    ))
    for run in runs:
        if len(run) < MIN_SECTIONS or len(run) > 4:
            continue
        seed = run[0]["region"]
        transforms = [(1, 1)]
        residual = 0.0
        # Reject ambiguous seed symmetry, even if a particular member matches.
        if any(_match_residual(seed, seed, sx, sy) is not None
               for sx, sy in ((-1, 1), (1, -1), (-1, -1))):
            continue
        for section in run[1:]:
            matches = []
            for sx, sy in ((-1, 1), (1, -1), (-1, -1)):
                error = _match_residual(seed, section["region"], sx, sy)
                if error is not None:
                    matches.append(((sx, sy), error))
            if len(matches) != 1 or matches[0][0] in transforms:
                break
            signs, error = matches[0]
            transforms.append(signs)
            residual = max(residual, error)
        if len(transforms) != len(run):
            continue
        candidate = _rewrite_mirrors(source, run, transforms)
        if candidate is None:
            continue
        evidence.append({
            "sketch_ids": [section["sketch_id"] for section in run],
            "extrude_ids": [section["extrude_id"] for section in run],
            "count": len(run),
            "plane": run[0]["plane"],
            "operation": run[0]["operation"],
            "target": run[0]["target"],
            "offset_mm": run[0]["values"][0],
            "distance_mm": run[0]["distance"],
            "sign_transforms": [list(signs) for signs in transforms],
            "maximum_match_residual_mm": residual,
            "match_tolerance_mm": FIT_TOLERANCE_MM,
            "source_lines_before": len(source.splitlines()),
            "source_lines_after": len(candidate.splitlines()),
            "status": "unverified_candidate",
            "scope": "Measured reflection; default geometry only, not recovered design intent",
        })
        source = candidate
    return source, evidence


def _runs(snapshot, mapping, key):
    """Discover consecutive supported sections with the requested common key."""
    if (snapshot.get("schema") != "snapshot/0.1"
            or snapshot["document"]["units"] != "mm"
            or snapshot["document"]["marker"] != len(snapshot["features"])):
        return []
    history = snapshot["features"]
    sketches = {entry["detail"]["id"]: entry for entry in snapshot["sketches"]
                if entry.get("detail")}
    fields = {row["field"]: row for row in mapping["scalar_fields"]}
    runs = []
    current = []
    index = 0
    while index + 1 < len(history):
        section = _section(history[index:index + 2], sketches, fields, snapshot.get("components", []))
        if section is None:
            if current:
                runs.append(current)
                current = []
            index += 1
            continue
        if current and key(section) != key(current[-1]):
            runs.append(current)
            current = []
        current.append(section)
        index += 2
    if current:
        runs.append(current)

    return runs


def _section(entries, sketches, fields, components):
    """Describe only a supported consecutive, single-region sketch and join/cut."""
    sketch, extrude = (entry.get("detail", {}) for entry in entries)
    if (sketch.get("type_name") != "Sketch"
            or extrude.get("type_name") != "ExtrudeFeature"):
        return None
    if any((entry.get("summary") or {}).get(flag) or (entry.get("detail") or {}).get(flag)
           for entry in entries for flag in ("warning", "error", "suppressed", "rolled_back")):
        return None
    try:
        sid, eid = sketch["id"], extrude["id"]
        sd, ed = sketch["definition"], extrude["definition"]
        owner = feature_component(extrude, components)
        target = ed.get("targets", ed.get("participants", [ed.get("body")]))
        extent = ed["extent"]
        if (ed["sketch"] != sid or ed["profiles"] != {"type": "all"}
                or ed["operation"] not in ("join", "cut")
                or not isinstance(target, list) or len(target) != 1
                or target[0] in (None, "*")
                or feature_component(sketch, components) != owner
                or extent.get("direction") != "positive" or extent.get("through_all")):
            return None
        plane = sd["plane"]
        if plane["type"] != "offset" or plane["base"]["type"] != "origin":
            return None
        name = plane["base"]["name"]
        if name not in ("XY", "XZ"):
            return None
        entry = sketches[sid]
        if any((entry.get("summary") or {}).get(flag) or entry["detail"].get(flag)
               for flag in ("warning", "error", "suppressed", "rolled_back")):
            return None
        measured = entry["detail"]
        frame = measured["world_plane"]
        x, y, axis = {"XY": ([1, 0, 0], [0, 1, 0], 2),
                      "XZ": ([1, 0, 0], [0, 0, -1], 1)}[name]
        offset_field = fields[f"f{sid}_offset"]
        distance_field = fields[f"f{eid}_distance"]
        offset, distance = offset_field["emitted_value"], distance_field["emitted_value"]
        if (any(field["native_unit"] != "mm" or field["factor"] != 1
                for field in (offset_field, distance_field))
                or offset_field["value_source"] != "measured_sketch_frame"
                or not _finite(offset) or not _finite(distance) or distance <= 0):
            return None
        origin = [0, 0, 0]
        origin[axis] = offset
        if frame["origin"] != origin or frame["x_dir"] != x or frame["y_dir"] != y:
            return None
        profile, = regions(measured)
        start, segments = profile
        if not any(segment[0] in ("arc", "through") for segment in segments):
            return None
        values = [offset, *start]
        topology = []
        for segment in segments:
            kind = segment[0]
            values.extend(segment[1])
            if kind == "line":
                topology.append((kind,))
            elif kind in ("arc", "through"):
                values.extend(segment[2])
                topology.append((kind, segment[3]) if kind == "arc" else (kind,))
            else:
                return None
        if not all(_finite(value) for value in values):
            return None
        variable = f"s{sid}"
        op = "+" if ed["operation"] == "join" else "-"
        statements = emit(measured, variable, name)
        block = [
            f"        # Native feature {sid}: Sketch",
            f"        with Sketch(name={sketch['name']!r}, plane={name!r}, offset=self.f{sid}_offset) as {variable}:",
            *("            " + line for line in statements),
            f"        # Native feature {eid}: ExtrudeFeature",
            f"        body = body {op} {variable}.extrude(self.f{eid}_distance, sym=False)",
        ]
        return {
            "signature": (name, owner, target, ed["operation"], extent,
                          distance, topology),
            "sketch_id": sid, "extrude_id": eid, "name": sketch["name"],
            "plane": name, "operation": ed["operation"], "target": target[0],
            "distance": distance, "topology": topology, "values": values, "region": profile,
            "fields": [offset_field, distance_field], "block": "\n".join(block) + "\n",
        }
    except (ValueError, KeyError, TypeError, IndexError, OverflowError):
        return None


def _match_residual(seed, target, sx, sy):
    """Match complete transformed curves under cyclic or reversed traversal."""
    def transformed(point):
        return (sx * point[0], sy * point[1])

    expected = []
    current = seed[0]
    for segment in seed[1]:
        kind, end, *extra = segment
        points = [transformed(current), transformed(end)]
        flag = None
        if extra:
            points.append(transformed(extra[0]))
        if kind == "arc":
            flag = extra[1] ^ (sx * sy < 0)
        expected.append((kind, points, flag))
        current = end
    actual = []
    current = target[0]
    for segment in target[1]:
        kind, end, *extra = segment
        points = [current, end]
        if extra:
            points.append(extra[0])
        actual.append((kind, points, extra[1] if kind == "arc" else None))
        current = end
    if len(expected) != len(actual):
        return None
    reverse = [(kind, [points[1], points[0], *points[2:]],
                not flag if kind == "arc" else None)
               for kind, points, flag in reversed(expected)]
    for traversal in (expected, reverse):
        for index in range(len(traversal)):
            rotated = traversal[index:] + traversal[:index]
            if any(a[0] != b[0] or a[2] != b[2] or len(a[1]) != len(b[1])
                   for a, b in zip(rotated, actual)):
                continue
            residual = max(abs(x - y) for a, b in zip(rotated, actual)
                           for p, q in zip(a[1], b[1]) for x, y in zip(p, q))
            if residual <= FIT_TOLERANCE_MM:
                return residual
    return None


def _rewrite_mirrors(source, run, transforms):
    old = "".join(section["block"] for section in run)
    if source.count(old) != 1:
        return None
    remaining = source.replace(old, "", 1)
    if any(re.search(r"\bs" + str(section["sketch_id"]) + r"\b", remaining)
           for section in run):
        return None
    first = run[0]
    names = _name_expression([section["name"] for section in run]).replace(
        "slice_index", "mirror_index"
    )
    op = "+" if first["operation"] == "join" else "-"
    start, segments = first["region"]

    def point(p):
        return f"(sx * {p[0]!r}, sy * {p[1]!r})"

    lines = [
        f"        # Native features {first['sketch_id']}–{run[-1]['extrude_id']}: measured mirrored profiles",
        "        for mirror_index, (sx, sy, offset, distance) in enumerate((",
    ]
    for section, (sx, sy) in zip(run, transforms):
        offset, distance = (field["field"] for field in section["fields"])
        lines.append(f"            ({sx}, {sy}, self.{offset}, self.{distance}),")
    lines.extend([
        "        )):",
        f"            with Sketch(name={names}, plane={first['plane']!r}, offset=offset) as section:",
        f"                profile = section.profile(start={point(start)})",
    ])
    for kind, end, *extra in segments:
        if kind == "line":
            lines.append(f"                profile.line_to({point(end)})")
        elif kind == "through":
            lines.append(f"                profile.arc_through_to({point(end)}, through={point(extra[0])})")
        else:
            clockwise = "sx == sy" if extra[1] else "sx != sy"
            lines.append(f"                profile.arc_center_to({point(end)}, center={point(extra[0])}, clockwise={clockwise})")
    lines.extend(["                profile.close()",
                  f"            body = body {op} section.extrude(distance, sym=False)"])
    if len(lines) >= len(old.splitlines()):
        return None
    return source.replace(old, "\n".join(lines) + "\n", 1)



def _fit(rows):
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        return None
    laws = [(round(first, 12), round((last - first) / (len(rows) - 1), 12))
            for first, last in zip(rows[0], rows[-1])]
    residual = max(abs(value - (base + index * step))
                   for index, row in enumerate(rows)
                   for value, (base, step) in zip(row, laws))
    if not isfinite(residual) or residual > FIT_TOLERANCE_MM:
        return None
    return laws, residual


def _rewrite(source, run, laws):
    old = "".join(section["block"] for section in run)
    if source.count(old) != 1:
        return None
    fields = [field for section in run for field in section["fields"]]
    for field in fields:
        name = field["field"]
        declaration = f"    {name} = {field['emitted_value']!r}\n"
        if source.count(declaration) != 1 or len(re.findall(r"\bself\." + name + r"\b", source)) != 1:
            return None
    # Ensure no later code consumes the individual sketch handles.
    remaining = source.replace(old, "", 1)
    if any(re.search(r"\bs" + str(section["sketch_id"]) + r"\b", remaining)
           for section in run):
        return None
    first = run[0]
    op = "+" if first["operation"] == "join" else "-"
    names = _name_expression([section["name"] for section in run])
    expressions = iter(_expression(base, step) for base, step in laws)
    offset = next(expressions)

    def point():
        return f"({next(expressions)}, {next(expressions)})"

    # The loop variable is local to the converter-generated build method.
    # It cannot collide with the converter's s<number>/f<number> handles.
    lines = [
        f"        # Native features {first['sketch_id']}–{run[-1]['extrude_id']}: measured progressive profiles",
        f"        for slice_index in range({len(run)}):",
        f"            with Sketch(name={names}, plane={first['plane']!r}, offset={offset}) as section:",
        f"                profile = section.profile(start={point()})",
    ]
    for kind, *flags in first["topology"]:
        end = point()
        if kind == "line":
            lines.append(f"                profile.line_to({end})")
        elif kind == "through":
            lines.append(f"                profile.arc_through_to({end}, through={point()})")
        else:
            lines.append(f"                profile.arc_center_to({end}, center={point()}, clockwise={flags[0]!r})")
    lines.extend(["                profile.close()",
                  f"            body = body {op} section.extrude({first['distance']!r}, sym=False)"])
    if next(expressions, None) is not None:
        return None
    replacement = "\n".join(lines) + "\n"
    source = source.replace(old, replacement, 1)
    for field in fields:
        source = source.replace(f"    {field['field']} = {field['emitted_value']!r}\n", "", 1)
    return source if len(source.splitlines()) < len(remaining.splitlines()) + len(old.splitlines()) else None


def _name_expression(names):
    matches = [re.fullmatch(r"(.*?)([0-9]+)", name) for name in names]
    if all(matches):
        prefix, first = matches[0].groups()
        if all(match[1] == prefix and match[2] == str(int(first) + index)
               for index, match in enumerate(matches)):
            return f"{prefix!r} + str(slice_index + {int(first)})"
    return f"{tuple(names)!r}[slice_index]"


def _expression(base, step):
    if step == 0:
        return repr(base)
    sign = "+" if step > 0 else "-"
    return f"{base!r} {sign} {abs(step)!r} * slice_index"


def _finite(value):
    return type(value) in (int, float) and isfinite(value)
