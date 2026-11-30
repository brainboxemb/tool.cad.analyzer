"""Readable construction guide from typed native records; exact evidence stays separate."""
import json
from .sketch_view import point_labels


def construction_outline(snapshot, diagrams=None):
    diagrams = diagrams or {}
    sketches = {s["summary"]["id"]:s for s in snapshot["sketches"]}
    params = {p["name"]:p for p in snapshot.get("parameters", [])}
    lines = overview(snapshot)
    lines += ["## Feature history — construction outline","",
              "Native timeline order. Step numbers are reading order; feature IDs are native references.",""]
    rows = []
    for i,item in enumerate(snapshot["features"],1):
        row,d = item["summary"],item["detail"]
        sketch = sketches.get(row["id"],{}).get("detail")
        rows.append((i,f"{row['id']} — {row.get('name','')}",state(item),describe(d,sketch,params)))
    lines += table(["Step","Feature","State","What happens"],rows)
    lines += ["","## Step-by-step construction",""]
    for i,item in enumerate(snapshot["features"],1):
        row,d = item["summary"],item["detail"]
        sketch = sketches.get(row["id"])
        lines += [f"### Step {i} — feature {row['id']}: {cell(row.get('name',row.get('type','')))}","",
                  describe(d,sketch["detail"] if sketch else None,params), "",f"State: **{state(item)}**.",""]
        if d and isinstance(d.get("definition"),dict):
            lines += table(["Property","Captured value"],properties(d["definition"]))
            if d.get("inputs"):
                lines += ["", "**Feature inputs — expressions and evaluated values**", ""] + table(
                    ["Input", "Parameter", "Expression", "Evaluated value", "Unit"],
                    [(p.get("label"),p.get("param"),p.get("expression"),
                      params.get(p.get("param"), {}).get("display_value",params.get(p.get("param"),{}).get("value")),
                      p.get("unit")) for p in d["inputs"]])
            for key in ("error","warning"):
                if d.get(key):
                    lines += ["",f"Native {key}: "+cell(val(d[key]))]
            if d.get("omitted"):
                lines += ["","Detail fields reported as omitted by timeline inspection: "+cell(compact(d["omitted"]))]
                if sketch and sketch["detail"] is not None:
                    lines += ["Sketch geometry is captured separately below."]
        if sketch:
            lines += [""] + sketch_section(sketch,diagrams)
        lines.append("")
    lines += ["## Explicit construction references","",
              "Typed references only; shared body names and adjacent operations are not proof of dependency.","",
              "| Consumer feature | Referenced feature | Native field |","| ---: | ---: | --- |"]
    ids = {x["summary"]["id"] for x in snapshot["features"]}
    found = False
    for item in snapshot["features"]:
        d = item["detail"]
        if not d or not isinstance(d.get("definition"),dict):
            continue
        definition = d["definition"]
        refs = []
        if d.get("type") == "extrude" and type(definition.get("sketch")) is int:
            refs.append(("sketch",definition["sketch"]))
        if d.get("type") == "pattern" and isinstance(definition.get("features"),list):
            refs.extend(("features",ref) for ref in definition["features"] if type(ref) is int)
        for field,ref in refs:
            found = True
            target = str(ref) if ref in ids else f"{ref} (not in captured timeline)"
            lines.append(f"| {item['summary']['id']} | {target} | {field} |")
    if not found:
        lines += ["","No explicit references recognized."]
    # Partial captures can contain a sketch without a corresponding feature summary.
    for key,item in sketches.items():
        if key not in ids:
            lines += ["",f"### Additional captured sketch {key}",""] + sketch_section(item,diagrams)
    return lines + [""]


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def cell(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def val(value):
    if value is None:
        return "Not captured"
    if isinstance(value, str):
        return value
    return compact(value)


def table(headers, rows):
    return ["| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |"] + [
            "| " + " | ".join(cell(val(x)) for x in row) + " |" for row in rows]


def definition_summary(definition):
    parts = []
    for key, value in definition.items():
        if key in ("edges", "faces") and isinstance(value, list):
            parts.append(f"{key}: {len(value)} selectors (exact values in context)")
        elif isinstance(value, dict):
            parts.append(f"{key}: " + ", ".join(f"{k}={compact(v)}" for k,v in value.items()))
        else:
            parts.append(f"{key}: {compact(value)}")
    return "; ".join(parts) or "No definition fields"


def state(item):
    row, d = item["summary"], item["detail"] or {}
    return "suppressed" if row.get("suppressed") or d.get("suppressed") else "rolled back" if row.get("rolled_back") or d.get("rolled_back") else "active"


def describe(d, sketch=None, params=None):
    if not d or not isinstance(d.get("definition"), dict):
        return "Definition not captured"
    v = d["definition"]
    t = d.get("type")
    get = lambda key: val(v.get(key))
    params = params or {}

    def dimension(label, expression):
        matches = [p for p in d.get("inputs", []) if p.get("label") == label]
        if len(matches) == 1:
            p = params.get(matches[0].get("param"), {})
            value = p.get("display_value", p.get("value"))
            if value is not None and p.get("unit") == matches[0].get("unit"):
                return f"{value:g} {p['unit']}" if isinstance(value, (int,float)) else f"{value} {p['unit']}"
        return val(expression) + " (native expression)"
    if t == "sketch":
        plane = v.get("plane", {})
        name = plane.get("name", plane.get("type", "unknown")) if isinstance(plane, dict) else val(plane)
        return f"Draw sketch on {name}; {len(sketch['curves'])} captured curves." if sketch and "curves" in sketch else f"Draw sketch on {name}."
    if t == "extrude":
        e = v.get("extent", {})
        extent = "through all" if e.get("through_all") else dimension("Distance", e.get("distance"))
        return f"Extrude sketch {get('sketch')} — {get('operation').replace('_',' ')}, {extent}, {val(e.get('direction'))}."
    if t == "fillet":
        return f"Round selected edges: radius {dimension('Radius', v.get('radius'))}."
    if t == "chamfer":
        return f"Bevel selected edges: distance {dimension('Distance', v.get('distance'))}."
    if t == "cylinder":
        return f"Cylinder {get('operation').replace('_',' ')} — radius {dimension('Radius', v.get('radius'))}, height {dimension('Height', v.get('height'))}, axis {get('axis')}."
    if t == "hole":
        h = v.get("hole", {})
        return f"Create {val(h.get('type'))} hole, diameter {dimension('Diameter', v.get('diameter'))}, depth {dimension('Depth', v.get('depth'))}, at {get('position')}."
    if t == "box":
        return f"Box {get('operation').replace('_',' ')} — length {dimension('Length', v.get('length'))}, width {dimension('Width', v.get('width'))}, height {dimension('Height', v.get('height'))}."
    if t == "pattern":
        return f"Pattern features {get('features')} ({val(v.get('pattern', {}).get('type'))})."
    return definition_summary(v)


def properties(definition):
    labels = {"component":"Component ID","sketch":"Source sketch ID","body_names":"Result body names",
              "body":"Target body","participants":"Participating bodies","targets":"Target bodies",
              "position":"Position (native XYZ)","base":"Base (native XYZ)","axis":"Axis vector",
              "direction":"Direction","radius":"Radius expression","diameter":"Diameter expression",
              "depth":"Depth expression","height":"Height expression","distance":"Distance expression",
              "cs_diameter":"Countersink diameter","cs_angle":"Countersink angle"}
    rows = []
    for k,v in definition.items():
        if k in ("edges","faces") and isinstance(v,list):
            rows.append((k.capitalize(),f"{len(v)} selectors (exact values in technical context)"))
        elif isinstance(v,dict):
            for sub,value in v.items():
                rows.append((f"{k.capitalize()} / {labels.get(sub,sub.replace('_',' ').capitalize())}",value))
        else:
            rows.append((labels.get(k,k.replace('_',' ').capitalize()),v))
    return rows


def sketch_section(item, diagrams):
    row, d = item["summary"], item["detail"]
    if d is None:
        return ["Sketch geometry not captured."]
    lines = ["**Sketch geometry**", ""]
    file, note = diagrams.get(row["id"], (None, ""))
    if file:
        lines.extend([f"![Sketch {row['id']} — captured geometry]({file})", "", note, ""])
    elif note:
        lines.extend([note,""])
    plane = d.get("world_plane", {})
    lines += table(["World frame", "XYZ"], [("Origin",plane.get("origin")),("Local u direction",plane.get("x_dir")),("Local v direction",plane.get("y_dir"))])
    lines.extend(["", "Local u/v coordinates are not world X/Y. World XYZ below is captured separately.", ""])
    labels = point_labels(d)
    if d.get("points"):
        lines += table(["Point", "Native ID", "Local (u,v)", "World (X,Y,Z)"],
                       [(labels.get(p["id"], "Origin"),p["id"],p.get("at"),p.get("world")) for p in d["points"]])
    lines.extend(["", "**Curves and connectivity**", ""])
    def point(c, key):
        p = c.get(key)
        return labels.get(p,p) if isinstance(p,str) else p
    rows = []
    for c in d.get("curves", []):
        t = c.get("type")
        if t == "line":
            geometry = f"{point(c,'start')} → {point(c,'end')}"
        elif t == "circle":
            geometry = f"Center {point(c,'center')}, R={val(c.get('radius'))}"
        else:
            geometry = definition_summary({k:v for k,v in c.items() if k not in ("id","type","construction","fixed","fully_constrained")})
        rows.append((c.get("id"),t,geometry,c.get("construction")))
    lines += table(["Curve ID","Type","Geometry","Construction"],rows)
    lines += ["",f"Solver: {val(d.get('status'))}; remaining DOF: {val(d.get('dof'))}.",
              f"Captured profiles: {len(d['profiles']) if isinstance(d.get('profiles'),list) else 'unknown'}."]
    if d.get("constraints"):
        lines += ["","**Constraints**",""] + table(["Type","Native definition"],[(c.get("type"),{k:v for k,v in c.items() if k!="type"}) for c in d["constraints"]])
    lines.append("")
    return lines


def overview(snapshot):
    lines = ["## Design overview",""]
    lines += table(["Property","Value"],[("Bodies",len(snapshot.get("bodies",[]))),("Timeline entries",len(snapshot["features"])),
                  ("Sketches",len(snapshot["sketches"])),("Native parameters",len(snapshot.get("parameters",[])))])
    for body in snapshot.get("bodies",[]):
        box = body.get("bbox",{})
        lo,hi = box.get("min"),box.get("max")
        if isinstance(lo,list) and isinstance(hi,list) and len(lo)==len(hi)==3:
            size = " × ".join(f"{b-a:.8g}" for a,b in zip(lo,hi))
        else:
            size = "Not captured"
        lines += ["",f"**Body: {cell(body['name'])}**",""] + table(["Measured property","Value"],[
            ("World extent X × Y × Z (mm)",size),("Volume (mm³)",body.get("volume_mm3")),("Closed",body.get("closed"))])
    return lines + [""]
