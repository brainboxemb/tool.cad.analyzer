"""Bounded deterministic translation of normalized native history to public SCPF."""
from math import isfinite, dist
from .profiles import emit, ProfileError
from ..model import feature_component
from ..analysis.placement_expressions import evaluate, ExpressionError
from .health import warning_kind


class Unsupported(ValueError):
    pass


def translate(snapshot):
    if snapshot.get("schema") != "snapshot/0.1" or snapshot["document"]["units"] != "mm":
        raise Unsupported("Unsupported snapshot schema/units")
    history = snapshot["features"]
    if any(not entry.get("detail") or type(entry["detail"].get("id")) is not int
           for entry in history):
        raise Unsupported("Missing or invalid native feature identity")
    if snapshot["document"]["marker"] != len(history) or len(snapshot["bodies"]) != 1:
        raise Unsupported("Only one body and complete active history")
    params = {p["name"]: p for p in snapshot["parameters"]}
    sketches = {s["detail"]["id"]: s["detail"] for s in snapshot["sketches"]}
    fields, lines, mapped = [], [], []
    scalar_fields = []
    pending = {}
    sources = {}
    source_warnings = []
    body = None
    component = None

    def scalar(detail, label, factor=1):
        inputs = [p for p in detail["inputs"] if p["label"] == label]
        if len(inputs) != 1:
            raise Unsupported(f"Missing unambiguous {label}")
        native = params[inputs[0]["param"]]
        if native.get("error"):
            raise Unsupported("Unresolved feature parameter")
        value = number(native["value"]) * factor
        # Independent editable defaults; native expression dependencies are not reconstructed.
        name = f"f{detail['id']}_{label.lower().replace(' ', '_')}"
        fields.append(f"    {name} = {value!r}")
        scalar_fields.append({
            "field": name,
            "feature_id": detail["id"],
            "feature_type": detail["type_name"],
            "parameter_id": inputs[0]["param"],
            "native_label": label,
            "native_unit": native.get("unit"),
            "native_expression": native.get("expression"),
            "native_value": native["value"],
            "factor": factor,
            "emitted_value": value,
            "quantity": ("diameter" if label == "Radius" and factor == 2 else
                         "top_diameter" if label == "Top radius" and factor == 2 else
                         label.lower().replace(" ", "_")),
            "value_source": "evaluated_parameter",
        })
        return "self." + name

    def append(detail, statement):
        lines.append(f"        # Native feature {detail['id']}: {detail['type_name']}")
        lines.extend("        " + row for row in statement.splitlines())
        mapped.append(detail["id"])

    def target_ok(d):
        targets = d.get("targets", d.get("participants", [d.get("body")]))
        if body is None or targets != [body]:
            raise Unsupported("Ambiguous or unsupported body target")

    for item in history:
        detail = item["detail"]
        if not detail or detail.get("suppressed") or detail.get("rolled_back") or detail.get("error") :
            raise Unsupported("Inactive or erroneous feature")
        warning = warning_kind(detail)
        if warning:
            if warning not in ("disconnected_join","empty_cut"):
                raise Unsupported(f"Unknown warning at feature {detail['id']}: {warning}")
            source_warnings.append({"id":detail["id"],"kind":warning,"message":detail["warning"]})
        d = detail["definition"]
        kind = detail["type_name"]
        try:
            owner = feature_component(detail, snapshot["components"])
        except ValueError as exc:
            raise Unsupported(str(exc)) from exc
        if component is None:
            component = owner
        if component != owner:
            raise Unsupported("Multiple feature components")
        if kind == "Sketch":
            s = sketches[detail["id"]]
            plane = d["plane"]
            frames = {"XY": ([1,0,0],[0,1,0],2), "XZ": ([1,0,0],[0,0,-1],1)}
            base = plane.get("base") if plane.get("type") == "offset" else plane
            if not isinstance(base,dict) or base.get("type") != "origin" or base.get("name") not in frames:
                raise Unsupported("Only principal origin/offset-plane frames")
            frame = s["world_plane"]
            name = base["name"]
            x, y, axis = frames[name]
            origin = [0,0,0]
            offset = ""
            if plane["type"] == "offset":
                offset = ", offset=" + scalar(detail,"Offset")
                native_offset = params[next(p["param"] for p in detail["inputs"] if p["label"]=="Offset")]["value"]
                origin[axis] = native_offset
                # The inspected frame is the actual kernel placement. Preserve its
                # full precision rather than the rounded display parameter.
                if abs(frame["origin"][axis]-native_offset)>1e-8:
                    raise Unsupported("Offset differs from measured frame")
                fields[-1] = fields[-1].split(" = ",1)[0] + " = " + repr(number(frame["origin"][axis]))
                scalar_fields[-1]["emitted_value"] = frame["origin"][axis]
                scalar_fields[-1]["value_source"] = "measured_sketch_frame"
                origin[axis] = frame["origin"][axis]
            if dist(frame["origin"],origin)>1e-8 or frame["x_dir"] != x or frame["y_dir"] != y:
                raise Unsupported("Unexpected native sketch frame")
            variable = f"s{detail['id']}"
            try:
                if len(s["profiles"]) == 1 and not s["profiles"][0].get("holes") and all(c["type"]=="line" for c in s["curves"]):
                    try:
                        points=polygon(s)
                        statements=[f"{variable}.add(Polygon2D({points!r}, plane={name!r}))"]
                    except Unsupported:
                        statements=emit(s,variable,name)
                else:
                    statements=emit(s,variable,name)
            except ProfileError as exc:
                raise Unsupported(f"Sketch {detail['id']}: {exc}") from exc
            pending[detail["id"]] = (detail, name, offset, statements)
            continue
        if kind == "ExtrudeFeature":
            if d["profiles"] != {"type":"all"} or d["sketch"] not in pending:
                raise Unsupported("Unsupported extrusion profile selection")
            sk, plane, offset, statements = pending.pop(d["sketch"])
            if d["extent"]["direction"] not in ("positive", "negative", "symmetric"):
                raise Unsupported("Unsupported extrusion direction")
            distance = scalar(detail, "Distance")
            direction = d["extent"]["direction"]
            sym = direction == "symmetric"
            if sym and d["extent"].get("convention") != "total_distance":
                raise Unsupported("Unknown symmetric distance convention")
            if direction == "negative":
                distance = "-" + distance
            append(sk, f"with Sketch(name={sk['name']!r}, plane={plane!r}{offset}) as s{sk['id']}:\n" + "\n".join("    "+stmt for stmt in statements))
            if d["operation"] == "new_body" and body is None and len(d["body_names"]) == 1:
                body = d["body_names"][0]
                append(detail, f"body = s{sk['id']}.extrude({distance}, sym={sym})")
            elif d["operation"] in ("cut","join"):
                target_ok(d)
                op = "-" if d["operation"]=="cut" else "+"
                append(detail, f"body = body {op} s{sk['id']}.extrude({distance}, sym={sym})")
            else:
                raise Unsupported("Unsupported extrusion operation")
        elif kind in ("FilletFeature", "ChamferFeature"):
            target_ok(d)
            edges = [vector(p, 3) for p in d["edges"]]
            if not edges:
                raise Unsupported("Empty edge selection")
            if kind == "FilletFeature":
                if d.get("turn", "auto") != "auto":
                    raise Unsupported("Unsupported fillet turn")
                append(detail, f"body = body.fillet({scalar(detail, 'Radius')}, edges={edges!r})")
            else:
                if "distance2" in d:
                    raise Unsupported("Asymmetric chamfer")
                append(detail, f"body = body.chamfer({scalar(detail, 'Distance')}, edges={edges!r})")
        elif kind in ("CylinderFeature","ConeFeature"):
            target_ok(d)
            if d["operation"] not in ("cut","join"):
                raise Unsupported("Only primitive cuts and joins")
            axis = vector(d["axis"], 3)
            axes = {(1,0,0):("X","LEFT"), (0,1,0):("Y","FRONT"), (0,0,1):("Z","BOTTOM")}
            if axis not in axes:
                raise Unsupported("Unsupported cylinder axis")
            a, anchor = axes[axis]
            try:
                pos = vector([evaluate(v,params) for v in d["base"]],3)
            except ExpressionError as exc:
                raise Unsupported(f"Feature {detail['id']} placement: {exc}") from exc
            diameter, height = scalar(detail, "Radius", 2), scalar(detail, "Height")
            coords = ", ".join(repr(x) for x in pos)
            constructor = "Cylinder"
            extra = ""
            if kind == "ConeFeature":
                constructor = "Cone"
                extra = ", top_d=" + scalar(detail,"Top radius",2)
            variable = f"f{detail['id']}"
            sources[detail["id"]] = variable
            op = "-" if d["operation"]=="cut" else "+"
            append(detail, f"{variable} = {constructor}(d={diameter}, h={height}{extra}, axis=Axis.{a}).at({coords}, anchor=Anchor.{anchor})\nbody = body {op} {variable}")
        elif kind == "RectangularPatternFeature":
            p = d["pattern"]
            if p["type"]!="rectangular" or set(p)!={"type","count1","dir1","spacing1"} or not d["features"] or any(i not in sources for i in d["features"]):
                raise Unsupported("Unsupported rectangular pattern source or dimensions")
            count = evaluate(p["count1"],params)
            if int(count)!=count or not 1<=count<=500:
                raise Unsupported("Invalid native pattern count")
            direction=vector(p["dir1"],3)
            spacing=scalar(detail,"Spacing")
            handles=", ".join(sources[i] for i in d["features"])
            append(detail, f"body = body.rectangular_pattern(({handles},), count={int(count)}, spacing={spacing}, direction={direction!r})")
        elif kind == "HoleFeature":
            target_ok(d)
            pos, direction = vector(d["position"], 3), vector(d["direction"], 3)
            args = f"d={scalar(detail, 'Diameter')}, depth={scalar(detail, 'Depth')}, direction={direction!r}"
            h = d["hole"]["type"]
            if h == "countersink":
                args += f", countersink_d={scalar(detail, 'Countersink diameter')}, countersink_angle={scalar(detail, 'Countersink angle')}"
                constructor = "CountersinkHole"
            elif h == "simple":
                constructor = "Hole"
            else:
                raise Unsupported(f"Unsupported hole type: {h}")
            append(detail, f"body = body - {constructor}({args}).at{pos!r}")
        else:
            raise Unsupported(f"Unsupported native feature {detail['id']}: {kind}")
    if pending or body is None or mapped != [x["detail"]["id"] for x in history]:
        raise Unsupported("Unconsumed or reordered history")
    # Reject non-identity or multiple occurrences rather than losing assembly transforms.
    components = snapshot["components"]
    children = [c for item in components for c in item.get("children", [])]
    identity = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
    if len(children) > 1 or any(c["transform"] != identity for c in children):
        raise Unsupported("Assembly placement not supported")
    source = "\n".join([
        '"""Generated from native evidence; independent editable feature values, not recovered design intent."""',
        "from scpf import Sketch, Polygon2D, Cylinder, Cone, Anchor, Axis, Hole, CountersinkHole",
        "", "class Reconstructed:", *fields, "", "    def build(self):", *lines, "        return body", "", "Reconstructed()", ""
    ])
    return source, {"mapped_feature_ids": mapped, "source_warnings": source_warnings,
                    "scalar_fields": scalar_fields, "limitations": [
        "Original constraints, expression dependencies and semantic parameter sharing are not reconstructed.",
        "Sketch coordinates and native edge picks are fixed; downstream edits are not qualified.",
        "Single body only; source component name and occurrence identity are not recovered."
    ]}


def number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise Unsupported(f"Not a finite numeric value: {value!r}")
    return value


def vector(value, n):
    if not isinstance(value, (list, tuple)) or len(value) != n:
        raise Unsupported("Invalid vector")
    return tuple(number(x) for x in value)


def polygon(sketch):
    """Walk connected curve identities, not arbitrary point-list order."""
    profiles = sketch["profiles"]
    if len(profiles) != 1 or profiles[0].get("holes"):
        raise Unsupported("Expected one simple closed region")
    curves = sketch["curves"]
    if not curves or any(c["type"] != "line" or c.get("construction") for c in curves):
        raise Unsupported("Only closed straight-line profiles are supported")
    if set(profiles[0]["curves"]) != {c["id"] for c in curves}:
        raise Unsupported("Unmatched profile curves")
    by_start = {c["start"]: c for c in curves}
    if len(by_start) != len(curves):
        raise Unsupported("Branched curve loop")
    start = curves[0]["start"]
    current = start
    points = []
    visited = set()
    for _ in curves:
        if current not in by_start or current in visited:
            raise Unsupported("Disconnected curve loop")
        visited.add(current)
        c = by_start[current]
        points.append(vector(c["start_at"], 2))
        nxt = by_start.get(c["end"])
        if nxt is None or vector(c["end_at"], 2) != vector(nxt["start_at"], 2):
            raise Unsupported("Inconsistent curve endpoints")
        current = c["end"]
    if current != start or len(points) < 3 or len(set(points)) != len(points):
        raise Unsupported("Not a single closed polygon")
    return points
